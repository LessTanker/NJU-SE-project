"""组装 HTTP 应用；不承载商品和预约的业务规则。"""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from .Controller import Controller
from .Database import Database
from .exceptions.BusinessException import BusinessException
from .infrastructure.SessionManager import SessionManager
from .main.Log import Log
from .Request import Request
from .Response import Response
from .tasks.ReservationExpiryTask import ReservationExpiryTask


class ApiApplication:
    FRONTEND = Path(__file__).resolve().parents[2] / "frontend"

    def __init__(self, database=None, *, demo=None):
        self.database = database or Database()
        self.clock, self.passwords = self.database.clock, self.database.passwords
        self.demo = (
            os.getenv("DEMO_MODE", "false").lower() == "true" if demo is None else demo
        )
        self.sessions = SessionManager(self.database)
        self.expiry = ReservationExpiryTask(self.database, self.sessions, self.clock)
        self.controller = Controller(
            self.database,
            self.sessions,
            self.passwords,
            self.clock,
            self.expiry,
            self.demo,
        )
        self.origins = set(
            os.getenv(
                "ALLOWED_ORIGINS",
                "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:8000,http://localhost:8000",
            ).split(",")
        )
        self._application = None
        self._logger = logging.getLogger(__name__)

    def build(self):
        if self._application is not None:
            return self._application
        app = FastAPI(title="南小闲plus API", version="2.0.0", lifespan=self._lifespan)
        app.state.database = self.database
        app.state.application = self
        self.controller.registerRoutes(app)
        for exception, handler in (
            (BusinessException, self._businessError),
            (RequestValidationError, self._validationError),
            (HTTPException, self._httpError),
            (IntegrityError, self._conflict),
            (SQLAlchemyError, self._databaseError),
            (Exception, self._unexpectedError),
        ):
            app.add_exception_handler(exception, handler)
        app.middleware("http")(self._protect)
        for route, folder in (
            ("/images", self.FRONTEND / "public/images"),
            ("/assets", self.FRONTEND / "dist/assets"),
        ):
            if folder.is_dir():
                app.mount(route, StaticFiles(directory=folder), name=route[1:])
        app.add_api_route("/", self._frontend, methods=["GET"], include_in_schema=False)
        self._application = app
        return app

    async def start(self):
        await asyncio.to_thread(self.database.initialize, self.demo)
        await asyncio.to_thread(self.expiry.runOnce)
        await self.expiry.start()

    async def stop(self):
        await self.expiry.stop()
        await asyncio.to_thread(self.database.close)

    @asynccontextmanager
    async def _lifespan(self, application):
        try:
            await self.start()
            yield
        finally:
            await self.stop()

    def _frontend(self):
        index = self.FRONTEND / "dist/index.html"
        if index.is_file():
            return FileResponse(index)
        return Response.success(
            {"message": "API 已启动；前端资源尚未构建", "docs": "/docs"}
        ).toHttpResponse()

    async def _protect(self, request, callNext):
        if request.url.path.startswith("/api/") and request.method not in (
            "GET",
            "HEAD",
        ):
            origin = request.headers.get("origin")
            if request.headers.get("x-requested-with") != "campus-web" or (
                origin and origin not in self.origins
            ):
                return await self._reject(request, "请求来源不允许", 403)
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 3_200_000:
                    return await self._reject(request, "请求内容过大", 413)
            request._body = bytes(body)
        response = await callNext(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    async def _reject(self, request, message, status, code=None):
        await asyncio.to_thread(self._auditFailure, request, message)
        response = Response.error(
            code or BusinessException(message, status).code, message, status
        ).toHttpResponse()
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def _auditFailure(self, request, message):
        try:
            with self.database.transaction(write=True) as session:
                now = self.clock.nowMilliseconds()
                user = self.sessions.resolveUser(
                    session, Request(request).getSessionToken(), now
                )
                self.database.save(
                    session,
                    Log.createEntry(
                        user,
                        "操作失败",
                        request.url.path,
                        f"{request.method} {request.url.path}：{message}",
                        now,
                        "失败",
                    ),
                )
        except SQLAlchemyError:
            self._logger.exception("数据库不可用，未能记录失败日志")

    async def _businessError(self, request, error):
        return await self._reject(request, error.message, error.status, error.code)

    async def _validationError(self, request, error):
        return await self._reject(request, "输入字段或格式不正确", 422)

    async def _httpError(self, request, error):
        return await self._reject(request, "接口或方法不允许", error.status_code)

    async def _conflict(self, request, error):
        return await self._reject(request, "记录冲突，请查询最新结果", 409)

    async def _databaseError(self, request, error):
        self._logger.error("数据库请求失败", exc_info=error)
        return Response.error(
            "DATABASE_UNAVAILABLE", "服务暂不可用；结果不明时请先查询个人记录", 503
        ).toHttpResponse()

    async def _unexpectedError(self, request, error):
        self._logger.error("请求未完成", exc_info=error)
        return await self._reject(
            request, "操作未完成；请先查询最新记录", 503, "INTERNAL_ERROR"
        )
