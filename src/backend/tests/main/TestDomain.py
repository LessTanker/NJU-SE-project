import unittest
from decimal import Decimal

from app.exceptions.BusinessException import BusinessException
from app.main.Admin import Admin
from app.main.Item import Item
from app.main.RegularUser import RegularUser
from app.main.Reservation import Reservation
from app.validators.ItemValidator import ItemValidator


class TestDomain(unittest.TestCase):
    def setUp(self):
        self.seller = RegularUser(phone="123")
        self.buyer = RegularUser(phone="456")
        self.admin = Admin()
        self.item = Item(
            seller_id=self.seller.id,
            title="商品",
            category="数码电子",
            image="/images/camera.svg",
            price=Decimal("9.99"),
            status="在售",
            created_at=0,
        )

    def test_expiry_boundary_and_accepted_reservation(self):
        row = Reservation.create(
            self.buyer, self.item, self.seller, "request-0001", 1, 0
        )
        self.assertFalse(row.expire(Reservation.DAY - 1, self.item))
        self.assertTrue(row.expire(Reservation.DAY, self.item))
        self.assertEqual("已超时", row.status)
        self.assertEqual("在售", self.item.status)
        self.assertFalse(row.expire(Reservation.DAY + 1, self.item))
        row = Reservation.create(
            self.buyer, self.item, self.seller, "request-0002", self.item.version, 0
        )
        row.accept(self.seller, Reservation.DAY - 1)
        self.assertFalse(row.expire(Reservation.DAY * 2, self.item))

    def test_seller_cannot_accept_at_exact_deadline(self):
        row = Reservation.create(
            self.buyer, self.item, self.seller, "request-0001", 1, 0
        )
        with self.assertRaises(BusinessException):
            row.accept(self.seller, Reservation.DAY)
        self.assertEqual("待确认", row.status)

    def test_snapshot_and_zero_timestamp_confirmation(self):
        row = Reservation.create(
            self.buyer, self.item, self.seller, "request-0001", 1, 0
        )
        self.item.title = "后续变化"
        row.accept(self.seller, 0)
        self.assertIsNone(row.confirmHandover(self.buyer, 0, self.item))
        trade = row.confirmHandover(self.seller, 0, self.item)
        self.assertEqual("商品", trade.snapshot["title"])
        self.assertEqual(Decimal("9.99"), trade.price)
        self.assertIsNone(row.confirmHandover(self.seller, 1, self.item))

    def test_foreign_item_and_nonparticipant_cannot_mutate_reservation(self):
        row = Reservation.create(
            self.buyer, self.item, self.seller, "request-0001", 1, 0
        )
        wrongItem = Item(status="预约中")
        with self.assertRaises(BusinessException):
            row.cancel(self.buyer, "取消", 1, wrongItem)
        with self.assertRaises(BusinessException):
            row.accept(self.buyer, 1)
        self.assertEqual("待确认", row.status)
        self.assertEqual("预约中", self.item.status)

    def test_role_permissions_and_invalid_item_input(self):
        self.assertFalse(self.admin.can("createReservation"))
        self.assertFalse(self.buyer.can("reviewItem"))
        self.seller.active = False
        self.assertFalse(self.seller.can("editItem", self.item))
        for value in ("0", "-1", "1.001", "NaN", "Infinity", "100000", "01.00"):
            with self.subTest(value=value), self.assertRaises(BusinessException):
                ItemValidator.validatePrice(value)
        with self.assertRaises(BusinessException):
            ItemValidator.validateImage("data:image/png;base64,bm90LWFuLWltYWdl")

    def test_failed_completion_preserves_confirmation(self):
        row = Reservation.create(
            self.buyer, self.item, self.seller, "request-0001", 1, 0
        )
        row.accept(self.seller, 1)
        row.confirmHandover(self.buyer, 2, self.item)
        self.item.status = "已下架"
        with self.assertRaises(BusinessException):
            row.confirmHandover(self.seller, 3, self.item)
        self.assertIsNone(row.seller_confirmed_at)
        self.assertEqual("已确认", row.status)
