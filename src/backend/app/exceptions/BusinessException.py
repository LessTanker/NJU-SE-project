"""可安全返回给客户端的业务错误。"""


class BusinessException(Exception):
    def __init__(self, message, status=409, code=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code or {
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            413: "CONTENT_TOO_LARGE",
            422: "INVALID_INPUT",
        }.get(status, "BUSINESS_ERROR")

    @staticmethod
    def require(condition, message, status=409):
        if not condition:
            raise BusinessException(message, status)

    @staticmethod
    def authenticate(user, role=None):
        BusinessException.require(user is not None, "请先登录后再操作", 401)
        BusinessException.require(
            role is None or user.role == role, "没有此操作权限", 403
        )
        return user
