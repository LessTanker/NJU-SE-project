"""显式设置 POSTGRES_TEST_URL 后，在独立 schema 中验证 PostgreSQL。"""

import asyncio
import os
import unittest
from uuid import uuid4

from app.ApiApplication import ApiApplication
from app.Database import Database
from app.main.Item import Item
from app.main.Reservation import Reservation
from app.main.Trade import Trade
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from tests.controllers.AsgiClient import AsgiClient


@unittest.skipUnless(os.getenv("POSTGRES_TEST_URL"), "未配置 PostgreSQL 测试连接")
class TestPostgreSQL(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.schema = "backend_test_" + uuid4().hex
        self.base = create_engine(os.environ["POSTGRES_TEST_URL"])
        self.engine = None
        self.owner = None
        with self.base.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{self.schema}"'))
        self.addAsyncCleanup(self._cleanup)
        self.engine = create_engine(
            os.environ["POSTGRES_TEST_URL"],
            connect_args={"options": "-csearch_path=" + self.schema},
        )
        self.database = Database(engine=self.engine)
        self.owner = ApiApplication(self.database, demo=True)
        self.app = self.owner.build()
        await self.owner.start()
        self.clients = {
            name: AsgiClient(self.app) for name in ("lin", "chen", "zhou", "admin")
        }
        for name in self.clients:
            await self._post(
                name,
                "/api/account",
                {"action": "login", "username": name, "password": "demo123"},
            )
            if name != "admin":
                await self._post(
                    name,
                    "/api/account",
                    {"action": "updateProfile", "name": name, "phone": "123456"},
                )

    async def _cleanup(self):
        if self.owner is not None:
            await self.owner.stop()
        if self.engine is not None:
            self.engine.dispose()
        # 仅删除本测试创建并精确记录的 schema，不触碰 public 等业务 schema。
        assert self.schema.startswith("backend_test_") and len(self.schema) == 45
        with self.base.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{self.schema}" CASCADE'))
        self.base.dispose()

    async def _post(self, name, path, data, expected=200):
        status, body, _ = await self.clients[name].request("POST", path, data)
        self.assertEqual(expected, status, body)
        return body.get("data")

    async def _published(self, title):
        item = await self._post(
            "lin",
            "/api/items",
            {
                "action": "save",
                "submit": True,
                "fields": {
                    "title": title,
                    "category": Item.CATEGORIES[0],
                    "price": "12.34",
                    "image": "/images/camera.svg",
                },
            },
            201,
        )
        return await self._post(
            "admin",
            "/api/admin",
            {
                "action": "review",
                "itemId": item["id"],
                "version": item["version"],
                "approved": True,
            },
        )

    async def test_trade_concurrency_expiry_and_audit_trigger(self):
        item = await self._published("PostgreSQL 成交测试")
        row = await self._post(
            "chen",
            "/api/reservations",
            {
                "action": "create",
                "itemId": item["id"],
                "version": item["version"],
                "requestId": "postgres-request",
            },
            201,
        )
        await self._post(
            "lin", "/api/reservations", {"action": "accept", "reservationId": row["id"]}
        )
        for name in ("chen", "lin", "lin"):
            await self._post(
                name,
                "/api/reservations",
                {"action": "confirm", "reservationId": row["id"]},
            )
        with self.database.transaction() as session:
            trades = self.database.query(
                session, Trade, (Trade.item_id == item["id"],)
            )["rows"]
            self.assertEqual(1, len(trades))
            self.assertEqual(12.34, float(trades[0].price))

        item = await self._published("PostgreSQL 并发测试")
        results = await asyncio.gather(
            *(
                self.clients[name].request(
                    "POST",
                    "/api/reservations",
                    {
                        "action": "create",
                        "itemId": item["id"],
                        "version": item["version"],
                        "requestId": name + "-concurrent",
                    },
                )
                for name in ("chen", "zhou")
            )
        )
        self.assertEqual([201, 409], sorted(result[0] for result in results))
        with self.database.transaction(write=True) as session:
            row = self.database.query(
                session, Reservation, (Reservation.item_id == item["id"],)
            )["rows"][0]
            row.created_at = self.owner.clock.nowMilliseconds() - Reservation.DAY
            reservationId = row.id
        self.assertEqual(1, self.owner.expiry.runOnce())
        with self.database.transaction() as session:
            self.assertFalse(
                self.database.get(session, Reservation, reservationId).isActive()
            )
        with self.assertRaises(SQLAlchemyError) as error:
            with self.database.transaction(write=True) as session:
                session.execute(text("UPDATE logs SET detail='changed'"))
        self.assertIn("append-only", str(error.exception))
