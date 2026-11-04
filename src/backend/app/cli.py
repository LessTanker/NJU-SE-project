"""数据库升级、演示数据及负责人授权建立管理员的命令行入口。"""

import argparse
import getpass
import importlib.util
import json
import re
from pathlib import Path

from sqlalchemy import func, select, text

from .db import make_engine, transaction
from .models import Item, Log, Reservation, Trade, User
from .security import now_ms, passwords
from .services import require

DATABASE = Path(__file__).resolve().parents[2] / "database"


def migrate(engine):
    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(20261104)"))
        connection.execute(
            text("CREATE TABLE IF NOT EXISTS schema_versions (version VARCHAR(100) PRIMARY KEY)")
        )
        applied = set(connection.execute(text("SELECT version FROM schema_versions")).scalars())
        for file in sorted((DATABASE / "migrations").glob("*.py")):
            if file.stem in applied:
                continue
            spec = importlib.util.spec_from_file_location(file.stem, file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            module.upgrade(connection)
            connection.execute(
                text("INSERT INTO schema_versions(version) VALUES (:version)"),
                {"version": file.stem},
            )


def seed_demo(engine):
    """只初始化空库，不提供清空或覆盖现有业务记录的入口。"""
    now = now_ms()

    def dates(value):
        if isinstance(value, list):
            return [dates(row) for row in value]
        if isinstance(value, dict):
            return {
                key: (
                    child + now
                    if (key.endswith("At") or key == "at") and isinstance(child, (int, float))
                    else dates(child)
                )
                for key, child in value.items()
            }
        return value

    data = dates(json.loads((DATABASE / "seeds/demo.json").read_text(encoding="utf-8")))
    with transaction(engine, write=True) as db:
        require(
            db.scalar(select(func.count()).select_from(User)) == 0,
            "数据库已有用户，拒绝覆盖演示数据",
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
                    name: value for name, value in fields.items() if name in model.__table__.columns
                }
                if model == User:
                    fields["password"] = passwords.hash("demo123")
                if model == Reservation:
                    fields.setdefault("request_id", "demo-" + fields["id"])
                if "snapshot" in fields:
                    fields["snapshot"]["version"] = 1
                db.add(model(**fields))
            db.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["migrate", "seed-demo", "create-admin"])
    parser.add_argument("username", nargs="?")
    args = parser.parse_args()
    engine = make_engine()
    if args.command == "migrate":
        migrate(engine)
    elif args.command == "seed-demo":
        migrate(engine)
        seed_demo(engine)
    else:
        require(
            args.username and re.fullmatch(r"[a-zA-Z0-9_\u4e00-\u9fff]{2,20}", args.username),
            "请提供合法管理员用户名",
        )
        password = getpass.getpass("管理员密码（至少 6 位）: ")
        require(6 <= len(password) <= 128, "密码长度不正确")
        require(password == getpass.getpass("再次输入: "), "两次密码不一致")
        migrate(engine)
        with transaction(engine, write=True) as db:
            db.add(
                User(
                    username=args.username,
                    name=args.username,
                    role="admin",
                    password=passwords.hash(password),
                    created_at=now_ms(),
                )
            )
    print("完成：" + args.command)


if __name__ == "__main__":
    main()
