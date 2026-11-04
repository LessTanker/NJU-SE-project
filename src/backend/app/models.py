"""关系表、外键与数据库级唯一性约束。时间统一保存为 UTC 毫秒。"""

from uuid import uuid4

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def uid():
    return uuid4().hex


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=uid)
    username: Mapped[str] = mapped_column(String(20), unique=True)
    password: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(String(20))
    department: Mapped[str] = mapped_column(String(40), default="")
    phone: Mapped[str] = mapped_column(String(30), default="")
    wechat: Mapped[str] = mapped_column(String(40), default="")
    role: Mapped[str] = mapped_column(String(10), default="user")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[int] = mapped_column(BigInteger)
    __table_args__ = (CheckConstraint("role IN ('user', 'admin')"),)


class LoginSession(Base):
    __tablename__ = "sessions"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    expires_at: Mapped[int] = mapped_column(BigInteger)


class Item(Base):
    __tablename__ = "items"
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=uid)
    seller_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(60), default="")
    category: Mapped[str] = mapped_column(String(20), default="")
    price: Mapped[float | None] = mapped_column(Numeric(7, 2), nullable=True)
    image: Mapped[str] = mapped_column(Text, default="")
    description: Mapped[str] = mapped_column(Text, default="")
    condition: Mapped[str] = mapped_column(String(30), default="")
    location: Mapped[str] = mapped_column(String(40), default="")
    status: Mapped[str] = mapped_column(String(12), default="草稿", index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[int] = mapped_column(BigInteger)
    published_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    version: Mapped[int] = mapped_column(default=1)
    __table_args__ = (
        CheckConstraint("price IS NULL OR (price >= 0.01 AND price <= 99999.99)"),
        CheckConstraint(
            "status IN ('草稿','待审','审核驳回','在售','预约中','已下架','违规下架','已售出')"
        ),
        Index("items_category_status", "category", "status"),
    )


class Reservation(Base):
    __tablename__ = "reservations"
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=uid)
    item_id: Mapped[str] = mapped_column(ForeignKey("items.id"), index=True)
    buyer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    seller_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    request_id: Mapped[str] = mapped_column(String(100))
    price: Mapped[float] = mapped_column(Numeric(7, 2))
    snapshot: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(12), default="待确认", index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[int] = mapped_column(BigInteger, index=True)
    accepted_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    buyer_confirmed_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    seller_confirmed_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    ended_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    completed_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    __table_args__ = (
        UniqueConstraint("buyer_id", "request_id"),
        CheckConstraint("buyer_id <> seller_id"),
        CheckConstraint("price >= 0.01 AND price <= 99999.99"),
        CheckConstraint("status IN ('待确认','已确认','已拒绝','已取消','已超时','已完成')"),
        Index(
            "one_active_reservation",
            "item_id",
            unique=True,
            postgresql_where=text("status IN ('待确认','已确认')"),
            sqlite_where=text("status IN ('待确认','已确认')"),
        ),
    )


class Trade(Base):
    __tablename__ = "trades"
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=uid)
    reservation_id: Mapped[str] = mapped_column(ForeignKey("reservations.id"), unique=True)
    item_id: Mapped[str] = mapped_column(ForeignKey("items.id"), unique=True)
    buyer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    seller_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    price: Mapped[float] = mapped_column(Numeric(7, 2))
    snapshot: Mapped[dict] = mapped_column(JSON)
    buyer_confirmed_at: Mapped[int] = mapped_column(BigInteger)
    seller_confirmed_at: Mapped[int] = mapped_column(BigInteger)
    completed_at: Mapped[int] = mapped_column(BigInteger, index=True)
    __table_args__ = (CheckConstraint("price >= 0.01 AND price <= 99999.99"),)


class Log(Base):
    __tablename__ = "logs"
    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=uid)
    actor_id: Mapped[str] = mapped_column(String(40), index=True)
    at: Mapped[int] = mapped_column(BigInteger, index=True)
    type: Mapped[str] = mapped_column(String(30), index=True)
    target_id: Mapped[str] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(Text)
    result: Mapped[str] = mapped_column(String(10), default="成功")
