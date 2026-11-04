"""密码只保存 Argon2 摘要；登录使用可撤销的随机会话。"""

import hashlib
import secrets
import time

from pwdlib import PasswordHash
from sqlalchemy import delete

from .models import LoginSession, User

passwords = PasswordHash.recommended()
DUMMY_HASH = passwords.hash(secrets.token_urlsafe(24))


def now_ms():
    return time.time_ns() // 1_000_000


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(db, token):
    login = db.get(LoginSession, token_hash(token)) if token else None
    if not login or login.expires_at <= now_ms():
        return None
    user = db.get(User, login.user_id)
    return user if user and user.active else None


def new_session(db, user):
    token = secrets.token_urlsafe(32)
    db.add(
        LoginSession(token=token_hash(token), user_id=user.id, expires_at=now_ms() + 12 * 3600_000)
    )
    return token


def revoke_sessions(db, user_id):
    db.execute(delete(LoginSession).where(LoginSession.user_id == user_id))
