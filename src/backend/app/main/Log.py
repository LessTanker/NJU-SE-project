"""Log 业务对象；持久化映射由 OrmMapping 单独配置。"""

from uuid import uuid4


class Log:
    id: str
    actor_id: str
    at: int
    type: str
    target_id: str
    detail: str
    result: str

    def __init__(self, **values):
        defaults = {
            "id": None,
            "actor_id": None,
            "at": None,
            "type": None,
            "target_id": None,
            "detail": None,
            "result": "成功",
        }
        defaults["id"] = uuid4().hex
        unknown = values.keys() - defaults.keys()
        if unknown:
            raise TypeError(f"Unknown fields: {sorted(unknown)}")
        for name, default in defaults.items():
            setattr(self, name, values.get(name, default))

    @classmethod
    def createEntry(cls, actor, operation, target, detail, now, result="成功"):
        return cls(
            actor_id=actor.id if actor else ("guest" if result == "失败" else "system"),
            type=operation,
            target_id=str(target)[:100],
            detail=detail,
            at=now,
            result=result,
        )
