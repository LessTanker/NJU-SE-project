"""Account registration, authentication and access policies."""

import hashlib
import secrets

from ..exceptions.BusinessException import BusinessException
from ..repositories import accounts as repo


def public(row):
    return {
        "id": str(row["id"]),
        "username": row["username"],
        "displayName": row["display_name"],
        "role": row["role"],
        "status": row["status"],
    }


def create_account(db, passwords, details, initial):
    username, password, display = details
    if initial:
        if repo.has_accounts(db):
            raise BusinessException("已完成初始化", 409, "ALREADY_INITIALIZED")
        display = "课程业务管理员"
    elif not repo.initialized(db):
        raise BusinessException("请先初始化", 409, "NOT_INITIALIZED")
    if repo.by_username(db, username):
        raise BusinessException("用户名已被占用", 409, "USERNAME_TAKEN")

    role = "admin" if initial else "buyer"
    row = repo.insert(
        db, username, passwords.hashPassword(password), display, role, initial
    )
    return public(row)


def digest(token):
    return hashlib.sha256(token.encode()).digest()


def login(db, passwords, details):
    name, password, _ = details
    row = repo.by_username(db, name)
    if (
        not passwords.verifyPassword(password, row and row["password_hash"])
        or row["status"] != "active"
    ):
        raise BusinessException("账号或密码无效", 401, "INVALID_CREDENTIALS")
    token = secrets.token_urlsafe(32)
    repo.save_session(db, digest(token), row["id"])
    return {"accessToken": token, "tokenType": "Bearer", "user": public(row)}


def authenticate(db, token):
    row = repo.by_session(db, digest(token))
    if row is None:
        raise BusinessException("请提供有效登录令牌", 401, "UNAUTHENTICATED")
    return row


def logout(db, token):
    repo.revoke_session(db, digest(token))


def list_accounts(db):
    return [public(row) for row in repo.list_accounts(db)]


def access_target(db, actor, key):
    target = repo.find_account(db, key)
    BusinessException.require(
        not target["initial"] and actor["id"] != target["id"],
        "不得修改本人或初始管理员",
        403,
    )
    return target


def update_access(db, row, role, status):
    if (row["role"], row["status"]) != (role, status):
        row = repo.change_access(db, row["id"], role, status)
    return public(row)
