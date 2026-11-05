"""独立的 SQLAlchemy 命令式映射；业务对象不继承 ORM 基类。"""

from threading import RLock
from uuid import uuid4

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import registry

from ..main.Admin import Admin
from ..main.Item import Item
from ..main.Log import Log
from ..main.LoginSession import LoginSession
from ..main.RegularUser import RegularUser
from ..main.Reservation import Reservation
from ..main.Trade import Trade
from ..main.User import User


class OrmMapping:
    _registry = None
    _lock = RLock()

    @staticmethod
    def _uid():
        return uuid4().hex

    def configure(self):
        with self._lock:
            if OrmMapping._registry is not None:
                return
            mapper = registry(metadata=MetaData())
            users = Table(
                "users",
                mapper.metadata,
                Column(
                    "id",
                    String(40),
                    primary_key=True,
                    default=self._uid,
                    nullable=False,
                ),
                Column("username", String(20), unique=True, nullable=False),
                Column("password", Text, nullable=False),
                Column("name", String(20), nullable=False),
                Column("department", String(40), default="", nullable=False),
                Column("phone", String(30), default="", nullable=False),
                Column("wechat", String(40), default="", nullable=False),
                Column("role", String(10), default="user", nullable=False),
                Column("active", Boolean, default=True, nullable=False),
                Column("reason", Text, default="", nullable=False),
                Column("created_at", BigInteger, nullable=False),
                CheckConstraint("role IN ('user', 'admin')"),
            )
            sessions = Table(
                "sessions",
                mapper.metadata,
                Column("token", String(64), primary_key=True, nullable=False),
                Column("user_id", ForeignKey("users.id"), index=True, nullable=False),
                Column("expires_at", BigInteger, nullable=False),
            )
            items = Table(
                "items",
                mapper.metadata,
                Column(
                    "id",
                    String(40),
                    primary_key=True,
                    default=self._uid,
                    nullable=False,
                ),
                Column("seller_id", ForeignKey("users.id"), index=True, nullable=False),
                Column("title", String(60), default="", nullable=False),
                Column("category", String(20), default="", nullable=False),
                Column("price", Numeric(7, 2), nullable=True),
                Column("image", Text, default="", nullable=False),
                Column("description", Text, default="", nullable=False),
                Column("condition", String(30), default="", nullable=False),
                Column("location", String(40), default="", nullable=False),
                Column(
                    "status", String(12), default="草稿", index=True, nullable=False
                ),
                Column("reason", Text, default="", nullable=False),
                Column("created_at", BigInteger, nullable=False),
                Column("published_at", BigInteger, nullable=True, index=True),
                Column("version", Integer, default=1, nullable=False),
                CheckConstraint(
                    "price IS NULL OR (price >= 0.01 AND price <= 99999.99)"
                ),
                CheckConstraint(
                    "status IN ('草稿','待审','审核驳回','在售','预约中','已下架','违规下架','已售出')"
                ),
                Index("items_category_status", "category", "status"),
            )
            reservations = Table(
                "reservations",
                mapper.metadata,
                Column(
                    "id",
                    String(40),
                    primary_key=True,
                    default=self._uid,
                    nullable=False,
                ),
                Column("item_id", ForeignKey("items.id"), index=True, nullable=False),
                Column("buyer_id", ForeignKey("users.id"), index=True, nullable=False),
                Column("seller_id", ForeignKey("users.id"), index=True, nullable=False),
                Column("request_id", String(100), nullable=False),
                Column("price", Numeric(7, 2), nullable=False),
                Column("snapshot", JSON, nullable=False),
                Column(
                    "status", String(12), default="待确认", index=True, nullable=False
                ),
                Column("reason", Text, default="", nullable=False),
                Column("created_at", BigInteger, index=True, nullable=False),
                Column("accepted_at", BigInteger, nullable=True),
                Column("buyer_confirmed_at", BigInteger, nullable=True),
                Column("seller_confirmed_at", BigInteger, nullable=True),
                Column("ended_at", BigInteger, nullable=True),
                Column("completed_at", BigInteger, nullable=True),
                UniqueConstraint("buyer_id", "request_id"),
                CheckConstraint("buyer_id <> seller_id"),
                CheckConstraint("price >= 0.01 AND price <= 99999.99"),
                CheckConstraint(
                    "status IN ('待确认','已确认','已拒绝','已取消','已超时','已完成')"
                ),
                Index(
                    "one_active_reservation",
                    "item_id",
                    unique=True,
                    postgresql_where=text("status IN ('待确认','已确认')"),
                    sqlite_where=text("status IN ('待确认','已确认')"),
                ),
            )
            trades = Table(
                "trades",
                mapper.metadata,
                Column(
                    "id",
                    String(40),
                    primary_key=True,
                    default=self._uid,
                    nullable=False,
                ),
                Column(
                    "reservation_id",
                    ForeignKey("reservations.id"),
                    unique=True,
                    nullable=False,
                ),
                Column("item_id", ForeignKey("items.id"), unique=True, nullable=False),
                Column("buyer_id", ForeignKey("users.id"), index=True, nullable=False),
                Column("seller_id", ForeignKey("users.id"), index=True, nullable=False),
                Column("price", Numeric(7, 2), nullable=False),
                Column("snapshot", JSON, nullable=False),
                Column("buyer_confirmed_at", BigInteger, nullable=False),
                Column("seller_confirmed_at", BigInteger, nullable=False),
                Column("completed_at", BigInteger, index=True, nullable=False),
                CheckConstraint("price >= 0.01 AND price <= 99999.99"),
            )
            logs = Table(
                "logs",
                mapper.metadata,
                Column(
                    "id",
                    String(40),
                    primary_key=True,
                    default=self._uid,
                    nullable=False,
                ),
                Column("actor_id", String(40), index=True, nullable=False),
                Column("at", BigInteger, index=True, nullable=False),
                Column("type", String(30), index=True, nullable=False),
                Column("target_id", String(100), nullable=False),
                Column("detail", Text, nullable=False),
                Column("result", String(10), default="成功", nullable=False),
            )
            mapper.map_imperatively(
                User, users, polymorphic_on=users.c.role, polymorphic_abstract=True
            )
            mapper.map_imperatively(
                RegularUser, inherits=User, polymorphic_identity="user"
            )
            mapper.map_imperatively(Admin, inherits=User, polymorphic_identity="admin")
            for model, table in (
                (Item, items),
                (Reservation, reservations),
                (Trade, trades),
                (Log, logs),
                (LoginSession, sessions),
            ):
                mapper.map_imperatively(model, table)
            OrmMapping._registry = mapper

    def getMetadata(self):
        self.configure()
        return self._registry.metadata
