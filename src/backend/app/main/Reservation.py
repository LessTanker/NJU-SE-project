"""Reservation 业务对象；持久化映射由 OrmMapping 单独配置。"""

from uuid import uuid4

from ..exceptions.BusinessException import BusinessException
from .Trade import Trade


class Reservation:
    DAY = 86_400_000
    ACTIVE = ("待确认", "已确认")
    id: str
    item_id: str
    buyer_id: str
    seller_id: str
    request_id: str
    price: float
    snapshot: dict
    status: str
    reason: str
    created_at: int
    accepted_at: int | None
    buyer_confirmed_at: int | None
    seller_confirmed_at: int | None
    ended_at: int | None
    completed_at: int | None

    def __init__(self, **values):
        defaults = {
            "id": None,
            "item_id": None,
            "buyer_id": None,
            "seller_id": None,
            "request_id": None,
            "price": None,
            "snapshot": None,
            "status": "待确认",
            "reason": "",
            "created_at": None,
            "accepted_at": None,
            "buyer_confirmed_at": None,
            "seller_confirmed_at": None,
            "ended_at": None,
            "completed_at": None,
        }
        defaults["id"] = uuid4().hex
        unknown = values.keys() - defaults.keys()
        if unknown:
            raise TypeError(f"Unknown fields: {sorted(unknown)}")
        for name, default in defaults.items():
            setattr(self, name, values.get(name, default))

    @classmethod
    def create(cls, buyer, item, seller, requestId, version, now):
        snapshot = item.createSnapshot()
        item.hold(buyer, seller, version)
        return cls(
            item_id=item.id,
            seller_id=seller.id,
            buyer_id=buyer.id,
            request_id=requestId,
            price=item.price,
            snapshot=snapshot,
            created_at=now,
        )

    def isActive(self):
        return self.status in self.ACTIVE

    def _authorize(self, actor, action):
        BusinessException.authenticate(actor)
        BusinessException.require(actor.can(action, self), "没有此操作权限", 403)

    def _active(self):
        BusinessException.require(self.isActive(), "预约已经结束，请查看最新记录")

    def _pendingSeller(self, seller, action, now):
        self._authorize(seller, action)
        self._active()
        BusinessException.require(self.status == "待确认", "只能处理待确认预约")
        BusinessException.require(now < self.created_at + self.DAY, "预约已超时")

    def _checkItem(self, item):
        BusinessException.require(item.id == self.item_id, "商品与预约不一致")

    def accept(self, seller, now):
        self._pendingSeller(seller, "acceptReservation", now)
        self.status, self.accepted_at = "已确认", now

    def reject(self, seller, reason, now, item):
        self._pendingSeller(seller, "rejectReservation", now)
        self._finish("已拒绝", reason or "卖家拒绝了预约", now, item)

    def cancel(self, actor, reason, now, item):
        self._authorize(actor, "cancelReservation")
        self._active()
        self._finish("已取消", reason or "参与者取消预约", now, item)

    def cancelByAdmin(self, admin, reason, now, item):
        self._authorize(admin, "cancelByAdmin")
        self._active()
        self._finish("已取消", reason, now, item)

    def _finish(self, status, reason, now, item):
        self._checkItem(item)
        self.status, self.reason, self.ended_at = status, reason, now
        item.release()

    def confirmHandover(self, actor, now, item):
        self._authorize(actor, "confirmHandover")
        if self.status == "已完成":
            return None
        self._active()
        BusinessException.require(self.status == "已确认", "卖家接受预约后才能确认交接")
        self._checkItem(item)
        key = (
            "buyer_confirmed_at" if actor.id == self.buyer_id else "seller_confirmed_at"
        )
        if getattr(self, key) is not None:
            return None
        BusinessException.require(item.status == "预约中", "商品状态与预约不一致")
        setattr(self, key, now)
        if self.buyer_confirmed_at is not None and self.seller_confirmed_at is not None:
            item.markSold()
            self.status, self.completed_at = "已完成", now
            return Trade.fromReservation(self)
        return None

    def expire(self, now, item):
        if self.status != "待确认" or now < self.created_at + self.DAY:
            return False
        self._finish("已超时", "卖家在 24 小时内未接受预约", now, item)
        return True
