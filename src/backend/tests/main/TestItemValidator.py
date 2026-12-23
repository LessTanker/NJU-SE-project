"""Boundary tests for the product price validator."""

import unittest
from decimal import Decimal

from app.exceptions.BusinessException import BusinessException
from app.validators.ItemValidator import ItemValidator


class TestItemValidator(unittest.TestCase):
    def test_optional_draft_price(self):
        for value in (None, ""):
            with self.subTest(value=value):
                self.assertIsNone(ItemValidator.validatePrice(value))

    def test_valid_prices_preserve_decimal_value(self):
        cases = (
            ("0.01", Decimal("0.01")),
            ("99999.99", Decimal("99999.99")),
            ("12.30", Decimal("12.30")),
            (12, Decimal("12")),
            (0.1, Decimal("0.1")),
        )
        for value, expected in cases:
            with self.subTest(value=value):
                result = ItemValidator.validatePrice(value)
                self.assertIsInstance(result, Decimal)
                self.assertEqual(expected.as_tuple(), result.as_tuple())

    def test_invalid_prices_return_validation_error(self):
        for value in (
            "0",
            "-0.01",
            "100000.00",
            "0.001",
            "1e2",
            "NaN",
            "Infinity",
            "abc",
            "01.20",
            " 12.30 ",
        ):
            with self.subTest(value=value):
                with self.assertRaises(BusinessException) as failure:
                    ItemValidator.validatePrice(value)
                self.assertEqual(422, failure.exception.status)
                self.assertEqual("INVALID_INPUT", failure.exception.code)
