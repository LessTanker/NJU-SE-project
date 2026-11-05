"""Trade 业务对象；持久化映射由 OrmMapping 单独配置。"""

from uuid import uuid4

from ..exceptions.BusinessException import BusinessException


class Trade:
    id: str
    reservation_id: str
    item_id: str
    buyer_id: str
    seller_id: str
    price: float
    snapshot: dict
    buyer_confirmed_at: int
    seller_confirmed_at: int
    completed_at: int

    def __init__(self, **values):
        defaults = {
            "id": None,
            "reservation_id": None,
            "item_id": None,
            "buyer_id": None,
            "seller_id": None,
            "price": None,
            "snapshot": None,
            "buyer_confirmed_at": None,
            "seller_confirmed_at": None,
            "completed_at": None,
        }
        defaults["id"] = uuid4().hex
        unknown = values.keys() - defaults.keys()
        if unknown:
            raise TypeError(f"Unknown fields: {sorted(unknown)}")
        for name, default in defaults.items():
            setattr(self, name, values.get(name, default))

    @classmethod
    def fromReservation(cls, reservation):
        BusinessException.require(
            reservation.status == "已完成"
            and reservation.buyer_confirmed_at is not None
            and reservation.seller_confirmed_at is not None,
            "双方确认交接后才能生成成交记录",
        )
        return cls(
            reservation_id=reservation.id,
            item_id=reservation.item_id,
            buyer_id=reservation.buyer_id,
            seller_id=reservation.seller_id,
            price=reservation.price,
            snapshot=dict(reservation.snapshot),
            buyer_confirmed_at=reservation.buyer_confirmed_at,
            seller_confirmed_at=reservation.seller_confirmed_at,
            completed_at=reservation.completed_at,
        )
