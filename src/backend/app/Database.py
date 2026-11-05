"""数据库资源、事务和数据访问。所有业务写入共享同一事务锁。"""

import importlib.util
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, delete, event, func, select, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.sql import Select

from .exceptions.BusinessException import BusinessException
from .infrastructure.Clock import Clock
from .infrastructure.OrmMapping import OrmMapping
from .infrastructure.PasswordHasher import PasswordHasher
from .main.Admin import Admin
from .main.Item import Item
from .main.Log import Log
from .main.LoginSession import LoginSession
from .main.RegularUser import RegularUser
from .main.Reservation import Reservation
from .main.Trade import Trade
from .main.User import User


class Database:
    DATA_ROOT = Path(__file__).resolve().parents[2] / "database"

    def __init__(self, url=None, *, engine=None, clock=None, passwords=None):
        self.mapping = OrmMapping()
        self.mapping.configure()
        self.clock = clock or Clock()
        self.passwords = passwords or PasswordHasher()
        if engine is None:
            url = url or os.getenv(
                "DATABASE_URL",
                "postgresql+psycopg://campus:campus@127.0.0.1:5432/campus",
            )
            options = (
                {"check_same_thread": False, "timeout": 30}
                if url.startswith("sqlite")
                else {}
            )
            extra = (
                {"poolclass": StaticPool}
                if url in ("sqlite://", "sqlite:///:memory:")
                else {}
            )
            engine = create_engine(
                url, pool_pre_ping=True, connect_args=options, **extra
            )
        self.engine = engine
        if engine.dialect.name == "sqlite":
            event.listen(engine, "connect", self._configureSqlite)

    @staticmethod
    def _configureSqlite(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=FULL")

    def initialize(self, demo=False):
        with self.engine.begin() as connection:
            if self.engine.dialect.name == "postgresql":
                connection.execute(text("SELECT pg_advisory_xact_lock(20261104)"))
            connection.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS schema_versions (version VARCHAR(100) PRIMARY KEY)"
                )
            )
            applied = set(
                connection.execute(
                    text("SELECT version FROM schema_versions")
                ).scalars()
            )
            for file in sorted((self.DATA_ROOT / "migrations").glob("*.py")):
                if file.stem in applied:
                    continue
                spec = importlib.util.spec_from_file_location(file.stem, file)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                module.InitialMigration.upgrade(connection, self.mapping.getMetadata())
                connection.execute(
                    text("INSERT INTO schema_versions(version) VALUES (:version)"),
                    {"version": file.stem},
                )
        if demo:
            self._seedDemo()

    @contextmanager
    def transaction(self, write=False):
        with Session(self.engine, expire_on_commit=False) as session:
            try:
                if write:
                    command = (
                        "SELECT pg_advisory_xact_lock(20261104)"
                        if self.engine.dialect.name == "postgresql"
                        else "BEGIN IMMEDIATE"
                    )
                    session.execute(text(command))
                yield session
                session.commit()
            except Exception:
                session.rollback()
                raise

    def get(self, session, entityType, key):
        return session.get(entityType, key)

    def query(self, session, entityType, conditions=(), options=None):
        options = options or {}
        statement = entityType if isinstance(entityType, Select) else select(entityType)
        statement = statement.where(*conditions)
        order = options.get("orderBy", ())
        if order:
            statement = statement.order_by(*order)
        page, size = options.get("page"), options.get("size")
        if page is not None:
            total = session.scalar(
                select(func.count()).select_from(statement.order_by(None).subquery())
            )
            statement = statement.offset((page - 1) * size).limit(size)
        rows = session.scalars(statement).all()
        return {
            "rows": rows,
            "total": total if page is not None else len(rows),
            "page": page,
            "size": size,
        }

    def save(self, session, entity):
        session.add(entity)
        session.flush()
        return entity

    def removeSessions(self, session, conditions):
        BusinessException.require(bool(conditions), "撤销会话必须指定条件")
        session.execute(delete(LoginSession).where(*conditions))

    def statistics(self, session, start, end):
        counts = dict(
            session.execute(
                select(Item.category, func.count())
                .where(Item.status == "在售")
                .group_by(Item.category)
            ).all()
        )
        return {
            "counts": [
                {"category": category, "count": counts.get(category, 0)}
                for category in Item.CATEGORIES
            ],
            "tradeCount": session.scalar(
                select(func.count())
                .select_from(Trade)
                .where(Trade.completed_at >= start, Trade.completed_at < end)
            ),
            "activeUsers": session.scalar(
                select(func.count())
                .select_from(User)
                .where(User.role == "user", User.active.is_(True))
            ),
        }

    def checkConnection(self):
        with self.engine.connect() as connection:
            return connection.scalar(text("SELECT 1")) == 1

    def close(self):
        self.engine.dispose()

    def _seedDemo(self):
        with self.transaction(write=True) as session:
            if self.query(session, User)["total"]:
                return
            now = self.clock.nowMilliseconds()
            data = self._shiftDates(
                json.loads(
                    (self.DATA_ROOT / "seeds/demo.json").read_text(encoding="utf-8")
                ),
                now,
            )
            for key, model in (
                ("users", User),
                ("items", Item),
                ("reservations", Reservation),
                ("trades", Trade),
                ("logs", Log),
            ):
                for source in data[key]:
                    fields = {
                        re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower(): value
                        for name, value in source.items()
                    }
                    fields = {
                        name: value
                        for name, value in fields.items()
                        if name in model.__mapper__.columns
                    }
                    recordType = model
                    if model is User:
                        recordType = (
                            Admin if fields.get("role") == "admin" else RegularUser
                        )
                        fields["password"] = self.passwords.hashPassword("demo123")
                    if model is Reservation:
                        fields.setdefault("request_id", "demo-" + fields["id"])
                    if "snapshot" in fields:
                        fields["snapshot"]["version"] = 1
                    self.save(session, recordType(**fields))

    @classmethod
    def _shiftDates(cls, value, now):
        if isinstance(value, list):
            return [cls._shiftDates(row, now) for row in value]
        if isinstance(value, dict):
            return {
                key: child + now
                if (key.endswith("At") or key == "at")
                and isinstance(child, (int, float))
                else cls._shiftDates(child, now)
                for key, child in value.items()
            }
        return value
