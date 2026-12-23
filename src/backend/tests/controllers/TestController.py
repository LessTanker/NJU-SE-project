import asyncio
import base64
import io
import unittest
from pathlib import Path
from uuid import uuid4

from PIL import Image

from app.ApiApplication import ApiApplication
from app.Database import Database
from app.infrastructure.PasswordHasher import PasswordHasher
from app.main.Admin import Admin
from app.main.Item import Item
from app.main.Log import Log
from app.main.RegularUser import RegularUser
from app.main.Reservation import Reservation
from app.main.Trade import Trade

from tests.controllers.AsgiClient import AsgiClient


class TestController(unittest.IsolatedAsyncioTestCase):
    ITEM_FIELDS = (
        "title",
        "category",
        "price",
        "image",
        "description",
        "condition",
        "location",
    )

    @classmethod
    def setUpClass(cls):
        cls.passwords = PasswordHasher()
        cls.passwordHash = cls.passwords.hashPassword("demo123")

    async def asyncSetUp(self):
        self.testRoot = Path(__file__).resolve().parents[2]
        self.temp = self.testRoot / (".test-" + uuid4().hex)
        self.temp.mkdir()
        assert self.temp.resolve().is_relative_to(self.testRoot)
        self.database = Database(
            "sqlite:///" + str(self.temp / "test.db"), passwords=self.passwords
        )
        self.application = ApiApplication(self.database, demo=False)
        self.app = self.application.build()
        await self.application.start()
        self.users, self.clients = {}, {}
        with self.database.transaction(write=True) as session:
            for name, role in (
                ("seller", RegularUser),
                ("buyer", RegularUser),
                ("other", RegularUser),
                ("admin", Admin),
            ):
                user = role(
                    username=name,
                    name=name,
                    password=self.passwordHash,
                    phone="123456",
                    created_at=self.application.clock.nowMilliseconds(),
                )
                self.database.save(session, user)
                token = self.application.sessions.createSession(
                    session, user, self.application.clock.nowMilliseconds()
                )
                self.users[name] = user
                self.clients[name] = AsgiClient(self.app, token)
        self.guest = AsgiClient(self.app)

    async def asyncTearDown(self):
        await self.application.stop()
        for file in self.temp.iterdir():
            file.unlink()
        self.temp.rmdir()

    async def _post(self, who, path, data, status=200):
        actual, body, _ = await self.clients[who].request("POST", path, data)
        self.assertEqual(status, actual, body)
        return body.get("data")

    async def _item(self, *, submit=True, title="测试商品"):
        return await self._post(
            "seller",
            "/api/items",
            {
                "action": "save",
                "fields": {
                    "title": title,
                    "category": "数码电子",
                    "price": "12.34",
                    "image": "/images/camera.svg",
                },
                "submit": submit,
            },
            201,
        )

    async def _published(self):
        item = await self._item()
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

    async def _reservation(self, item, requestId="request-0001"):
        return await self._post(
            "buyer",
            "/api/reservations",
            {
                "action": "create",
                "itemId": item["id"],
                "version": item["version"],
                "requestId": requestId,
            },
            201,
        )

    async def test_complete_trade_privacy_and_idempotency(self):
        item = await self._published()
        row = await self._reservation(item)
        again = await self._post(
            "buyer",
            "/api/reservations",
            {
                "action": "create",
                "itemId": item["id"],
                "version": item["version"],
                "requestId": "request-0001",
            },
        )
        self.assertEqual(row["id"], again["id"])
        _, state, _ = await self.clients["buyer"].request("GET", "/api/state")
        seller = next(
            user
            for user in state["data"]["users"]
            if user["id"] == self.users["seller"].id
        )
        self.assertNotIn("phone", seller)
        self.assertNotIn("password", str(state))
        await self._post(
            "other",
            "/api/reservations",
            {"action": "accept", "reservationId": row["id"]},
            403,
        )
        await self._post(
            "seller",
            "/api/reservations",
            {"action": "accept", "reservationId": row["id"]},
        )
        _, state, _ = await self.clients["buyer"].request("GET", "/api/state")
        self.assertEqual(
            "123456",
            next(
                user
                for user in state["data"]["users"]
                if user["id"] == self.users["seller"].id
            )["phone"],
        )
        for who in ("buyer", "buyer", "seller", "seller"):
            await self._post(
                who,
                "/api/reservations",
                {"action": "confirm", "reservationId": row["id"]},
            )
        with self.database.transaction() as session:
            self.assertEqual(
                "已完成", self.database.get(session, Reservation, row["id"]).status
            )
            self.assertEqual(
                "已售出", self.database.get(session, Item, item["id"]).status
            )
            trades = self.database.query(session, Trade)["rows"]
            self.assertEqual(1, len(trades))
            self.assertEqual(12.34, float(trades[0].price))
            self.assertEqual("测试商品", trades[0].snapshot["title"])

    async def test_account_registration_login_profile_logout(self):
        status, body, headers = await self.guest.request(
            "POST",
            "/api/account",
            {"action": "register", "username": "new_user", "password": "demo123"},
        )
        self.assertEqual(201, status, body)
        self.assertIn(b"HttpOnly", headers[b"set-cookie"])
        self.assertIn(b"SameSite=strict", headers[b"set-cookie"])
        status, state, _ = await self.guest.request("GET", "/api/state")
        self.assertEqual("new_user", state["data"]["user"]["name"])
        status, _, _ = await self.guest.request(
            "POST",
            "/api/account",
            {"action": "updateProfile", "name": "新用户", "phone": "987"},
        )
        self.assertEqual(200, status)
        await self.guest.request("POST", "/api/account", {"action": "logout"})
        _, state, _ = await self.guest.request("GET", "/api/state")
        self.assertIsNone(state["data"]["user"])
        status, _, _ = await self.guest.request(
            "POST",
            "/api/account",
            {"action": "login", "username": "new_user", "password": "wrong123"},
        )
        self.assertEqual(401, status)
        status, _, _ = await self.guest.request(
            "POST",
            "/api/account",
            {"action": "login", "username": "new_user", "password": "demo123"},
        )
        self.assertEqual(200, status)

    async def test_validation_csrf_and_admin_permissions(self):
        for data in (
            {
                "action": "register",
                "username": "bad_user",
                "password": "demo123",
                "role": "admin",
            },
            {"action": "__dict__"},
        ):
            status, body, _ = await self.guest.request("POST", "/api/account", data)
            self.assertEqual(422, status, body)
            self.assertFalse(body["ok"])
        status, _, _ = await self.guest.request("POST", "/api/account", raw=b"{bad")
        self.assertEqual(422, status)
        status, _, _ = await self.guest.request(
            "POST",
            "/api/account",
            {"action": "logout"},
            headers={"origin": "https://evil.example"},
        )
        self.assertEqual(403, status)
        status, _, _ = await self.guest.request(
            "POST",
            "/api/account",
            {"action": "logout"},
            headers={"x-requested-with": ""},
        )
        self.assertEqual(403, status)
        for url in (
            "/api/items?page=0",
            "/api/items?minimum=nan",
            "/api/items?minimum=10&maximum=1",
            "/api/items?size=101",
        ):
            status, _, _ = await self.guest.request("GET", url)
            self.assertEqual(422, status, url)
        status, _, _ = await self.clients["buyer"].request(
            "GET", "/api/admin?view=logs"
        )
        self.assertEqual(403, status)
        status, _, _ = await self.guest.request(
            "POST", "/api/items", {"action": "save", "fields": {}}
        )
        self.assertEqual(401, status)

    async def test_concurrent_buyers_only_create_one_reservation(self):
        item = await self._published()
        results = await asyncio.gather(
            *(
                self.clients[who].request(
                    "POST",
                    "/api/reservations",
                    {
                        "action": "create",
                        "itemId": item["id"],
                        "version": item["version"],
                        "requestId": who + "-request",
                    },
                )
                for who in ("buyer", "other")
            )
        )
        self.assertEqual([201, 409], sorted(result[0] for result in results))
        with self.database.transaction() as session:
            self.assertEqual(1, self.database.query(session, Reservation)["total"])

    async def test_request_limits_boolean_types_and_date_overflow(self):
        status, _, _ = await self.guest.request(
            "POST", "/api/account", raw=b"x" * 3_200_001
        )
        self.assertEqual(413, status)
        for data in (
            {"action": "save", "fields": {}, "submit": "true"},
            {"action": "save", "fields": {"price": True}},
            {"action": "save", "fields": {"sellerId": "other"}},
        ):
            status, _, _ = await self.clients["seller"].request(
                "POST", "/api/items", data
            )
            self.assertEqual(422, status)
        status, _, _ = await self.clients["admin"].request(
            "GET", "/api/admin?view=statistics&start=9999-12-31&end=9999-12-31"
        )
        self.assertEqual(422, status)

    async def test_stale_version_and_failed_confirmation_do_not_mutate(self):
        item = await self._published()
        await self._post(
            "seller",
            "/api/items",
            {
                "action": "takeOffShelf",
                "itemId": item["id"],
                "version": item["version"] - 1,
            },
            409,
        )
        row = await self._reservation(item)
        await self._post(
            "buyer",
            "/api/reservations",
            {"action": "confirm", "reservationId": row["id"]},
            409,
        )
        with self.database.transaction() as session:
            self.assertEqual(
                "待确认", self.database.get(session, Reservation, row["id"]).status
            )
            self.assertEqual(
                "预约中", self.database.get(session, Item, item["id"]).status
            )
            self.assertEqual(0, self.database.query(session, Trade)["total"])
            failed = self.database.query(session, Log, (Log.result == "失败",))["rows"]
            self.assertEqual(2, len(failed))

    async def test_item_lifecycle_queries_and_review_rejection(self):
        item = await self._item(submit=False)
        status, _, _ = await self.guest.request("GET", "/api/items/" + item["id"])
        self.assertEqual(401, status)
        fields = {key: item[key] for key in self.ITEM_FIELDS}
        item = await self._post(
            "seller",
            "/api/items",
            {
                "action": "save",
                "itemId": item["id"],
                "version": item["version"],
                "fields": fields,
                "submit": True,
            },
        )
        item = await self._post(
            "seller",
            "/api/items",
            {"action": "withdraw", "itemId": item["id"], "version": item["version"]},
        )
        item = await self._post(
            "seller",
            "/api/items",
            {
                "action": "save",
                "itemId": item["id"],
                "version": item["version"],
                "fields": fields,
                "submit": True,
            },
        )
        await self._post(
            "admin",
            "/api/admin",
            {
                "action": "review",
                "itemId": item["id"],
                "version": item["version"],
                "approved": False,
            },
            422,
        )
        item = await self._post(
            "admin",
            "/api/admin",
            {
                "action": "review",
                "itemId": item["id"],
                "version": item["version"],
                "approved": False,
                "reason": "信息不全",
            },
        )
        self.assertEqual("审核驳回", item["status"])
        published = await self._published()
        status, data, _ = await self.guest.request(
            "GET", "/api/items?q=测试&sort=low&page=1&size=1"
        )
        self.assertEqual(200, status, data)
        self.assertEqual(1, data["data"]["total"])
        status, data, _ = await self.guest.request(
            "GET", "/api/items/" + published["id"]
        )
        self.assertEqual(200, status)
        self.assertNotIn("phone", data["data"]["seller"])
        await self._post(
            "seller",
            "/api/items",
            {
                "action": "takeOffShelf",
                "itemId": published["id"],
                "version": published["version"],
            },
        )

    async def test_reject_cancel_and_competing_reservations(self):
        item = await self._published()
        row = await self._reservation(item)
        await self._post(
            "other",
            "/api/reservations",
            {
                "action": "create",
                "itemId": item["id"],
                "version": item["version"],
                "requestId": "other-request",
            },
            409,
        )
        await self._post(
            "seller",
            "/api/reservations",
            {"action": "reject", "reservationId": row["id"], "reason": "暂不出售"},
        )
        with self.database.transaction() as session:
            item = self.database.get(session, Item, item["id"]).createSnapshot()
        row = await self._reservation(item, "request-0002")
        await self._post(
            "buyer",
            "/api/reservations",
            {"action": "cancel", "reservationId": row["id"]},
        )
        with self.database.transaction() as session:
            self.assertEqual(
                "在售", self.database.get(session, Item, item["id"]).status
            )

    async def test_price_log_only_records_a_change_in_amount(self):
        draft = {"action": "save", "fields": {"title": "价格测试", "price": "12.30"}}
        item = await self._post("seller", "/api/items", draft, 201)
        draft.update(itemId=item["id"], version=item["version"])
        draft["fields"]["price"] = "12.3"
        item = await self._post("seller", "/api/items", draft)
        draft.update(version=item["version"])
        draft["fields"]["price"] = "13.00"
        await self._post("seller", "/api/items", draft)

        with self.database.transaction() as session:
            logs = self.database.query(
                session, Log, (Log.target_id == item["id"], Log.type == "改价")
            )["rows"]
            self.assertEqual(["12.30 → 13.00"], [log.detail for log in logs])

    async def test_corrupt_png_returns_validation_error_and_saves_no_draft(self):
        with io.BytesIO() as buffer:
            Image.new("RGB", (1, 1), "white").save(buffer, "PNG")
            raw = bytearray(buffer.getvalue())
        raw[raw.index(b"IDAT") + len(b"IDAT")] ^= 1
        image = "data:image/png;base64," + base64.b64encode(raw).decode("ascii")
        title = "损坏图片测试"
        status, body, _ = await self.clients["seller"].request(
            "POST",
            "/api/items",
            {"action": "save", "fields": {"title": title, "image": image}},
        )
        self.assertEqual(422, status, body)
        self.assertEqual("INVALID_INPUT", body["error"]["code"])
        with self.database.transaction() as session:
            result = self.database.query(session, Item, (Item.title == title,))
            self.assertEqual(0, result["total"])

    async def test_violation_disabling_inspection_and_admin_queries(self):
        item = await self._published()
        row = await self._reservation(item)
        await self._post(
            "admin",
            "/api/admin",
            {
                "action": "removeViolation",
                "itemId": item["id"],
                "version": item["version"] + 1,
                "reason": "违规",
            },
        )
        with self.database.transaction() as session:
            self.assertEqual(
                "已取消", self.database.get(session, Reservation, row["id"]).status
            )
            self.assertEqual(
                "违规下架", self.database.get(session, Item, item["id"]).status
            )
            logs = self.database.query(
                session, Log, (Log.target_id == row["id"], Log.type == "系统取消")
            )["rows"]
            self.assertEqual(
                [("system", "商品违规下架：违规", "成功")],
                [(log.actor_id, log.detail, log.result) for log in logs],
            )
        await self._post(
            "seller",
            "/api/items",
            {
                "action": "save",
                "submit": True,
                "fields": {
                    "title": "测试商品",
                    "category": "数码电子",
                    "price": "12.34",
                    "image": "/images/camera.svg",
                },
            },
            409,
        )
        item = await self._publishedWithTitle("另一件商品")
        await self._reservation(item, "request-0003")
        await self._post(
            "admin",
            "/api/admin",
            {"action": "inspectUser", "userId": self.users["seller"].id},
            422,
        )
        result = await self._post(
            "admin",
            "/api/admin",
            {
                "action": "inspectUser",
                "userId": self.users["seller"].id,
                "reason": "核查举报",
            },
        )
        self.assertEqual("123456", result["user"]["phone"])
        await self._post(
            "admin",
            "/api/admin",
            {
                "action": "disableUser",
                "userId": self.users["seller"].id,
                "reason": "违规",
            },
        )
        _, state, _ = await self.clients["seller"].request("GET", "/api/state")
        self.assertIsNone(state["data"]["user"])
        with self.database.transaction() as session:
            self.assertEqual(
                "已下架", self.database.get(session, Item, item["id"]).status
            )
        for url in (
            "/api/admin?view=logs",
            "/api/admin?view=statistics&start=2020-01-01&end=2099-01-01",
        ):
            status, data, _ = await self.clients["admin"].request("GET", url)
            self.assertEqual(200, status, data)

    async def _publishedWithTitle(self, title):
        item = await self._item(title=title)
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
