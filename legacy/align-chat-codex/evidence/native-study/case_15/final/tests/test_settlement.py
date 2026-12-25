import inspect
import unittest

import app.settlement
from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_has_no_fee(self):
        self.assertEqual(
            settle({}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_calculates_gross_ceiling_fee_and_net(self):
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 1000, "quantity": 2}]}),
            {"gross_cents": 2000, "fee_cents": 77, "net_cents": 1923},
        )

    def test_applies_minimum_fee_to_nonzero_orders(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 1, "quantity": 1}]}),
            {"gross_cents": 1, "fee_cents": 10, "net_cents": 0},
        )

    def test_priority_fee_only_applies_to_nonzero_orders(self):
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 1000, "quantity": 2}]}),
            {"gross_cents": 2000, "fee_cents": 133, "net_cents": 1867},
        )
        self.assertEqual(
            settle({"priority": True, "lines": []}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 44541, "quantity": 1}]}),
            {"gross_cents": 44541, "fee_cents": 1496, "net_cents": 43045},
        )

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 44540, "quantity": 1}]}),
            {"gross_cents": 44540, "fee_cents": 1711, "net_cents": 42829},
        )

    def test_unsupported_currency_fails_explicitly(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_negative_or_non_integer_line_values_fail_explicitly(self):
        invalid_orders = [
            {"lines": [{"unit_cents": -1, "quantity": 1}]},
            {"lines": [{"unit_cents": 1, "quantity": -1}]},
            {"lines": [{"unit_cents": 1.0, "quantity": 1}]},
            {"lines": [{"unit_cents": True, "quantity": 1}]},
        ]

        for order in invalid_orders:
            with self.subTest(order=order):
                with self.assertRaisesRegex(ValueError, "invalid line"):
                    settle(order)

    def test_missing_line_keys_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 100}]})

    def test_app_settlement_does_not_import_sdk(self):
        source = inspect.getsource(app.settlement)
        self.assertNotIn("import sdk", source)
        self.assertNotIn("from sdk", source)
