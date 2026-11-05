import os

from fastapi.responses import JSONResponse

from .infrastructure.SessionManager import SessionManager


class Response:
    def __init__(self, body, status=200):
        self._native = JSONResponse(body, status_code=status)

    @classmethod
    def success(cls, data=None, status=200):
        return cls({"ok": True, "data": data}, status)

    @classmethod
    def error(cls, code, message, status):
        return cls({"ok": False, "error": {"code": code, "message": message}}, status)

    def setSessionCookie(self, token):
        self._native.set_cookie(
            SessionManager.COOKIE,
            token,
            httponly=True,
            samesite="strict",
            path="/api",
            secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
            max_age=SessionManager.MAX_AGE,
        )
        return self

    def clearSessionCookie(self):
        self._native.delete_cookie(SessionManager.COOKIE, path="/api")
        return self

    def toHttpResponse(self):
        return self._native
