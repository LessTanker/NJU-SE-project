import unittest

from app.Database import Database
from app.infrastructure.PasswordHasher import PasswordHasher
from app.main.Admin import Admin
from app.main.Item import Item
from app.main.Log import Log
from app.main.RegularUser import RegularUser
from app.main.Reservation import Reservation
from app.main.User import User
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


class TestDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.passwords = PasswordHasher()

    def setUp(self):
        self.database = Database("sqlite:///:memory:", passwords=self.passwords)
        self.database.initialize()

    def tearDown(self):
        self.database.close()

    def test_inheritance_roundtrip_and_required_columns(self):
        with self.database.transaction(write=True) as session:
            user = RegularUser(
                username="user", name="用户", password="hash", created_at=0
            )
            admin = Admin(
                username="admin", name="管理员", password="hash", created_at=0
            )
            self.database.save(session, user)
            self.database.save(session, admin)
        with self.database.transaction() as session:
            self.assertIsInstance(
                self.database.get(session, User, user.id), RegularUser
            )
            self.assertIsInstance(self.database.get(session, User, admin.id), Admin)
        for table in self.database.mapping.getMetadata().tables.values():
            for column in table.columns:
                if column.name not in (
                    "price",
                    "published_at",
                    "accepted_at",
                    "buyer_confirmed_at",
                    "seller_confirmed_at",
                    "ended_at",
                    "completed_at",
                ):
                    self.assertFalse(column.nullable, (table.name, column.name))

    def test_failed_transaction_rolls_back_all_changes(self):
        with self.assertRaises(IntegrityError):
            with self.database.transaction(write=True) as session:
                for _ in range(2):
                    self.database.save(
                        session,
                        RegularUser(
                            username="same", name="用户", password="hash", created_at=0
                        ),
                    )
        with self.database.transaction() as session:
            self.assertEqual(0, self.database.query(session, User)["total"])

    def test_audit_log_is_append_only(self):
        with self.database.transaction(write=True) as session:
            log = self.database.save(
                session, Log.createEntry(None, "操作", "target", "detail", 0)
            )
        for statement in ("UPDATE logs SET detail='changed'", "DELETE FROM logs"):
            with self.subTest(statement=statement), self.assertRaises(IntegrityError):
                with self.database.transaction(write=True) as session:
                    session.execute(text(statement))
        with self.database.transaction() as session:
            self.assertEqual("detail", self.database.get(session, Log, log.id).detail)

    def test_demo_initialization_is_idempotent_and_preserves_data(self):
        self.database.initialize(demo=True)
        with self.database.transaction() as session:
            before = {
                model: self.database.query(session, model)["total"]
                for model in (User, Item, Reservation, Log)
            }
        self.database.initialize(demo=True)
        with self.database.transaction() as session:
            self.assertEqual(
                before,
                {
                    model: self.database.query(session, model)["total"]
                    for model in before
                },
            )
            self.assertEqual(4, before[User])

    def test_only_one_active_reservation_per_item(self):
        self.database.initialize(demo=True)
        with self.database.transaction() as session:
            active = next(
                row
                for row in self.database.query(session, Reservation)["rows"]
                if row.isActive()
            )
        with self.assertRaises(IntegrityError):
            with self.database.transaction(write=True) as session:
                duplicate = Reservation(
                    item_id=active.item_id,
                    buyer_id=active.buyer_id,
                    seller_id=active.seller_id,
                    request_id="different-request",
                    price=active.price,
                    snapshot=active.snapshot,
                    created_at=0,
                )
                self.database.save(session, duplicate)
