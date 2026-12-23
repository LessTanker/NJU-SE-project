"""Public market API with Bearer authentication."""

import hmac
import os
import re
import sqlite3

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from ...exceptions.BusinessException import BusinessException
from ...infrastructure.PasswordHasher import PasswordHasher
from ...repositories import database
from ...repositories.accounts import initialized
from ...services import accounts, items
from . import validators


def bearer(request):
    headers = request.headers.getlist("authorization")
    match = len(headers) == 1 and re.fullmatch(
        r"(?i:Bearer) +([A-Za-z0-9._~-]+)", headers[0]
    )
    if not match:
        raise BusinessException("请提供 Bearer 令牌", 401, "UNAUTHENTICATED")
    return match[1]


def dispatch(db, request, raw, passwords, bootstrap_token):
    method, path = request.method, request.url.path
    if path == "/v1/ready":
        return 200, {
            "ready": True,
            "contract": "common-v1",
            "project": "market",
            "initialized": initialized(db),
        }
    if path == "/v1/bootstrap":
        if not bootstrap_token or not hmac.compare_digest(
            bearer(request).encode(), bootstrap_token
        ):
            raise BusinessException("初始化令牌无效", 401, "UNAUTHENTICATED")
        return 201, accounts.create_account(
            db, passwords, validators.credentials(request, raw), True
        )
    if path == "/v1/accounts" and method == "POST":
        details = validators.credentials(request, raw, register=True)
        return 201, accounts.create_account(db, passwords, details, False)
    if path == "/v1/auth/login":
        return 200, accounts.login(db, passwords, validators.credentials(request, raw))

    token = bearer(request)
    actor = accounts.authenticate(db, token)
    if path == "/v1/me":
        return 200, accounts.public(actor)
    if path == "/v1/auth/logout":
        accounts.logout(db, token)
        return 204, None
    if path == "/v1/item" and method == "GET":
        return 200, items.read_items(db, validators.item_id(request))

    BusinessException.require(actor["role"] == "admin", "需要管理员权限", 403)
    if path == "/v1/accounts":
        return 200, {"items": accounts.list_accounts(db)}
    if method == "PUT":
        key = request.path_params["accountId"]
        validators.check(validators.IDENTIFIER.fullmatch(key))
        target = accounts.access_target(db, actor, key)
        return 200, accounts.update_access(db, target, *validators.access(request, raw))
    key = validators.item_id(request)
    if method == "POST":
        return 201, items.create_item(db, actor["id"], validators.cents(request, raw))
    if method == "PATCH":
        return 200, items.update_price(db, key, validators.cents(request, raw))
    items.delete_item(db, key)
    return 204, None


def create_app(path):
    passwords = PasswordHasher()
    bootstrap_token = os.environ.get("COURSE_BOOTSTRAP_TOKEN", "").encode()
    database.initialize(path)

    def handle(request, raw):
        headers = {"Cache-Control": "no-store"}
        try:
            with database.transaction(path, request.method != "GET") as db:
                status, result = dispatch(db, request, raw, passwords, bootstrap_token)
        except BusinessException as exc:
            if exc.status == 401:
                headers["WWW-Authenticate"] = (
                    'MarketLogin realm="common-v1"'
                    if exc.code == "INVALID_CREDENTIALS"
                    else "Bearer"
                )
            status, result = exc.status, {"code": exc.code, "message": exc.message}
        except sqlite3.Error:
            status, result = 503, {"code": "NOT_READY", "message": "存储暂不可用"}
        if status == 204:
            return Response(status_code=204, headers=headers)
        return JSONResponse(result, status_code=status, headers=headers)

    async def endpoint(request):
        return await run_in_threadpool(handle, request, await request.body())

    return Starlette(
        routes=[
            Route("/v1/ready", endpoint, methods=["GET"]),
            Route("/v1/bootstrap", endpoint, methods=["POST"]),
            Route("/v1/accounts", endpoint, methods=["POST", "GET"]),
            Route("/v1/auth/login", endpoint, methods=["POST"]),
            Route("/v1/auth/logout", endpoint, methods=["POST"]),
            Route("/v1/me", endpoint, methods=["GET"]),
            Route("/v1/accounts/{accountId}/access", endpoint, methods=["PUT"]),
            Route("/v1/item", endpoint, methods=["POST", "GET", "PATCH", "DELETE"]),
        ]
    )
