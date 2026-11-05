"""LoginSession 业务对象；持久化映射由 OrmMapping 单独配置。"""


class LoginSession:
    token: str
    user_id: str
    expires_at: int

    def __init__(self, **values):
        defaults = {"token": None, "user_id": None, "expires_at": None}
        unknown = values.keys() - defaults.keys()
        if unknown:
            raise TypeError(f"Unknown fields: {sorted(unknown)}")
        for name, default in defaults.items():
            setattr(self, name, values.get(name, default))

    def isExpired(self, now):
        return self.expires_at <= now
