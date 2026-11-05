"""User 业务对象；持久化映射由 OrmMapping 单独配置。"""

from abc import ABC, abstractmethod
from uuid import uuid4

from ..exceptions.BusinessException import BusinessException


class User(ABC):
    id: str
    username: str
    password: str
    name: str
    department: str
    phone: str
    wechat: str
    role: str
    active: bool
    reason: str
    created_at: int

    def __init__(self, **values):
        defaults = {
            "id": None,
            "username": None,
            "password": None,
            "name": None,
            "department": "",
            "phone": "",
            "wechat": "",
            "role": "user",
            "active": True,
            "reason": "",
            "created_at": None,
        }
        defaults["id"] = uuid4().hex
        defaults["role"] = self.ROLE
        unknown = values.keys() - defaults.keys()
        if unknown:
            raise TypeError(f"Unknown fields: {sorted(unknown)}")
        for name, default in defaults.items():
            setattr(self, name, values.get(name, default))

    @abstractmethod
    def can(self, action, target=None):
        """判断角色与对象归属权限；具体状态规则由业务对象检查。"""

    def updateProfile(self, data):
        BusinessException.require(self.can("updateProfile"), "没有此操作权限", 403)
        for key in ("name", "department", "phone", "wechat"):
            if key in data:
                setattr(self, key, data[key])

    def hasContact(self):
        return bool(self.phone or self.wechat)

    def disable(self, actor, reason):
        BusinessException.require(
            actor is not None and actor.can("disableUser", self), "没有此操作权限", 403
        )
        BusinessException.require(
            self.role != "admin" and self.active, "该账号不可停用"
        )
        BusinessException.require(reason, "请填写停用原因", 422)
        self.active, self.reason = False, reason
