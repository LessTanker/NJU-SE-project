"""HTTP 接口。页面不持有数据库状态或权限裁决权。"""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from . import queries, schemas, services
from .db import make_engine, transaction
from .models import LoginSession
from .security import current_user, now_ms, token_hash

COOKIE = "campus_session"
FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
logger = logging.getLogger(__name__)


def create_app(engine=None, *, demo=None):
    engine = engine or make_engine()
    demo = os.getenv("DEMO_MODE", "false").lower() == "true" if demo is None else demo
    origins = set(
        os.getenv(
            "ALLOWED_ORIGINS",
            "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:8000,http://localhost:8000",
        ).split(",")
    )

    def maintenance():
        with transaction(engine, write=True) as db:
            services.expire(db, now_ms())
            db.execute(delete(LoginSession).where(LoginSession.expires_at <= now_ms()))

    @asynccontextmanager
    async def lifespan(_):
        maintenance()
        stop = asyncio.Event()

        async def sweep():
            while not stop.is_set():
                try:
                    await asyncio.wait_for(stop.wait(), timeout=30)
                except TimeoutError:
                    try:
                        await asyncio.to_thread(maintenance)
                    except SQLAlchemyError:
                        logger.exception("预约超时任务暂时失败，将重试")

        task = asyncio.create_task(sweep())
        yield
        stop.set()
        await task

    app = FastAPI(title="南小闲plus API", version="1.0.0", lifespan=lifespan)
    app.state.engine = engine

    def audit_failure(request, message):
        # 失败业务回滚后，另开事务记录拒绝结果；不记录请求体或凭据。
        with transaction(engine, write=True) as db:
            user = current_user(db, request.cookies.get(COOKIE))
            services.log(
                db,
                user,
                "操作失败",
                request.url.path.split("/")[-1],
                f"{request.method} {request.url.path}：{message}",
                now_ms(),
                "失败",
            )

    @app.exception_handler(services.RuleError)
    async def rule_error(request, error):
        await asyncio.to_thread(audit_failure, request, str(error))
        return JSONResponse({"detail": str(error)}, status_code=error.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, _):
        await asyncio.to_thread(audit_failure, request, "输入字段或格式不正确")
        return JSONResponse({"detail": "输入字段或格式不正确"}, status_code=422)

    @app.exception_handler(HTTPException)
    async def http_error(request, error):
        if request.url.path.startswith("/api/"):
            await asyncio.to_thread(audit_failure, request, "接口或方法不允许")
        return JSONResponse({"detail": "接口或方法不允许"}, status_code=error.status_code)

    @app.exception_handler(IntegrityError)
    async def conflict(request, _):
        await asyncio.to_thread(audit_failure, request, "记录冲突，请查询最新结果")
        return JSONResponse({"detail": "记录冲突，请查询最新结果"}, status_code=409)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, error):
        logger.error("数据库请求失败：%s", type(error).__name__)
        return JSONResponse({"detail": "服务暂不可用；结果不明时请先查询个人记录"}, status_code=503)

    @app.exception_handler(Exception)
    async def unexpected_error(request, error):
        logger.error("请求未完成：%s", type(error).__name__)
        try:
            await asyncio.to_thread(audit_failure, request, "请求未完成")
        except SQLAlchemyError:
            logger.error("数据库不可用，未能保存本次失败日志")
        return JSONResponse({"detail": "操作未完成；请先查询最新记录"}, status_code=503)

    @app.middleware("http")
    async def protect(request, call_next):
        if request.url.path.startswith("/api/") and request.method not in ("GET", "HEAD"):
            origin = request.headers.get("origin")
            if request.headers.get("x-requested-with") != "campus-web" or (
                origin and origin not in origins
            ):
                await asyncio.to_thread(audit_failure, request, "请求来源不允许")
                return JSONResponse({"detail": "请求来源不允许"}, status_code=403)
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 3_200_000:
                    await asyncio.to_thread(audit_failure, request, "请求内容过大")
                    return JSONResponse({"detail": "请求内容过大"}, status_code=413)
            request._body = bytes(body)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def run(request, operation, *, write=False, expire=False):
        with transaction(engine, write=write) as db:
            if expire:
                services.expire(db, now_ms())
            user = current_user(db, request.cookies.get(COOKIE))
            result = operation(db, user, now_ms())
            db.flush()
            return result

    def session_response(token, status_code=200):
        response = JSONResponse({"ok": True}, status_code=status_code)
        response.set_cookie(
            COOKIE,
            token,
            httponly=True,
            samesite="strict",
            path="/api",
            secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
            max_age=12 * 3600,
        )
        return response

    @app.get("/api/health")
    def health():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "database": engine.dialect.name}

    @app.get("/api/state")
    def state(request: Request):
        return run(
            request, lambda db, user, _: queries.state(db, user, demo), write=True, expire=True
        )

    @app.post("/api/auth/register", status_code=201)
    def register(request: Request, data: schemas.Credentials):
        token = run(request, lambda db, _, now: services.register(db, data, now), write=True)
        return session_response(token, 201)

    @app.post("/api/auth/login")
    def login(request: Request, data: schemas.Credentials):
        token = run(request, lambda db, _, now: services.login(db, data, now), write=True)
        return session_response(token)

    @app.post("/api/auth/logout")
    def logout(request: Request):
        def operation(db, user, now):
            token = request.cookies.get(COOKIE)
            if token:
                db.execute(delete(LoginSession).where(LoginSession.token == token_hash(token)))
            if user:
                services.log(db, user, "退出", user.id, "撤销当前会话", now)
            return {"ok": True}

        result = run(request, operation, write=True)
        response = JSONResponse(result)
        response.delete_cookie(COOKIE, path="/api")
        return response

    @app.patch("/api/profile")
    def profile(request: Request, data: schemas.Profile):
        return run(request, lambda db, user, now: services.profile(db, user, data, now), write=True)

    @app.get("/api/items")
    def items(
        request: Request,
        q: str = "",
        category: str = "",
        status: str = "",
        admin: bool = False,
        minimum: float | None = Query(None, ge=0, allow_inf_nan=False),
        maximum: float | None = Query(None, ge=0, allow_inf_nan=False),
        sort: str = "new",
        page: int = Query(1, ge=1),
        size: int = Query(24, ge=1, le=100),
    ):
        maintenance()
        return run(
            request,
            lambda db, user, _: queries.items(
                db,
                user,
                admin=admin,
                q=q,
                category=category,
                status=status,
                minimum=minimum,
                maximum=maximum,
                sort=sort,
                page=page,
                size=size,
            ),
        )

    @app.get("/api/items/{item_id}")
    def item(request: Request, item_id: str):
        maintenance()
        return run(request, lambda db, user, _: queries.item_detail(db, user, item_id))

    @app.post("/api/items", status_code=201)
    def create_item(request: Request, data: schemas.SaveItem):
        return run(
            request, lambda db, user, now: services.save_item(db, user, data, now), write=True
        )

    @app.put("/api/items/{item_id}")
    def update_item(request: Request, item_id: str, data: schemas.SaveItem):
        return run(
            request,
            lambda db, user, now: services.save_item(db, user, data, now, item_id),
            write=True,
        )

    @app.post("/api/items/{item_id}/{action}")
    def item_action(request: Request, item_id: str, action: str, data: schemas.ItemAction):
        return run(
            request,
            lambda db, user, now: services.item_action(db, user, item_id, action, data, now),
            write=True,
            expire=True,
        )

    @app.post("/api/reservations", status_code=201)
    def reserve(request: Request, itemId: str, data: schemas.Reserve):
        return run(
            request,
            lambda db, user, now: queries.reservation_data(
                services.reserve(db, user, itemId, data, now)
            ),
            write=True,
            expire=True,
        )

    @app.get("/api/reservations/{reservation_id}")
    def reservation(request: Request, reservation_id: str):
        def operation(db, user, _):
            services.authenticated(user)
            row = services.get(db, services.Reservation, reservation_id)
            services.require(user.id in (row.buyer_id, row.seller_id), "无权查看该预约", 403)
            return queries.reservation_data(row)

        return run(request, operation)

    @app.post("/api/reservations/{reservation_id}/{action}")
    def reservation_action(
        request: Request, reservation_id: str, action: str, data: schemas.Reason
    ):
        return run(
            request,
            lambda db, user, now: queries.reservation_data(
                services.reservation_action(db, user, reservation_id, action, data, now)
            ),
            write=True,
            expire=True,
        )

    @app.post("/api/admin/users/{user_id}/disable")
    def disable(request: Request, user_id: str, data: schemas.Reason):
        return run(
            request,
            lambda db, user, now: services.disable_user(db, user, user_id, data, now),
            write=True,
            expire=True,
        )

    @app.post("/api/admin/users/{user_id}/inspect")
    def inspect(request: Request, user_id: str, data: schemas.Reason):
        return run(
            request, lambda db, user, now: queries.inspect(db, user, user_id, data, now), write=True
        )

    @app.get("/api/admin/logs")
    def logs(
        request: Request,
        actor: str = "",
        kind: str = "",
        start: str = "",
        end: str = "",
        page: int = Query(1, ge=1),
        size: int = Query(50, ge=1, le=100),
    ):
        return run(
            request,
            lambda db, user, _: queries.logs(
                db, user, actor=actor, kind=kind, start=start, end=end, page=page, size=size
            ),
        )

    @app.get("/api/admin/stats")
    def statistics(request: Request, start: str, end: str):
        maintenance()
        return run(request, lambda db, user, _: queries.statistics(db, user, start, end))

    # 构建后可由同一个入口提供页面；开发时使用 Vite 的 /api 代理。
    for route, folder in (
        ("/images", FRONTEND / "public/images"),
        ("/assets", FRONTEND / "dist/assets"),
    ):
        if folder.is_dir():
            app.mount(route, StaticFiles(directory=folder), name=route[1:])

    @app.get("/")
    def frontend():
        index = FRONTEND / "dist/index.html"
        if index.is_file():
            return FileResponse(index)
        return {"message": "API 已启动；请启动前端开发服务器或先构建前端", "docs": "/docs"}

    return app


app = create_app()
