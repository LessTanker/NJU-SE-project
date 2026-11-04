"""连接与事务边界；SQLite 仅供不安装 PostgreSQL 时本地验证。"""

import os
from contextlib import contextmanager

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://campus:campus@127.0.0.1:5432/campus")


def make_engine(url=DATABASE_URL):
    options = {"check_same_thread": False, "timeout": 30} if url.startswith("sqlite") else {}
    engine = create_engine(url, pool_pre_ping=True, connect_args=options)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def configure(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=FULL")

    return engine


@contextmanager
def transaction(engine, *, write=False):
    with Session(engine, expire_on_commit=False) as session:
        try:
            # 所有业务写入遵守同一事务锁，包含停用账号等跨商品操作。
            # 数据库约束提供第二层保护；读请求无需取得此锁。
            if write:
                if engine.dialect.name == "postgresql":
                    session.execute(text("SELECT pg_advisory_xact_lock(20261104)"))
                else:
                    session.execute(text("BEGIN IMMEDIATE"))
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
