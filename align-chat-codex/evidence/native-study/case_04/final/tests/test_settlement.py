import inspect
import unittest

import app.settlement
from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_no_fee(self):
        self.assertEqual(
            settle({}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_applies_active_contract_197_rate_with_ceiling_rounding(self):
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 10001, "quantity": 1}]}),
            {"gross_cents": 10001, "fee_cents": 139, "net_cents": 9862},
        )

    def test_applies_minimum_fee_for_nonzero_orders(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 1, "quantity": 1}]}),
            {"gross_cents": 1, "fee_cents": 33, "net_cents": 0},
        )

    def test_priority_fee_applies_only_to_nonzero_orders(self):
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 5000, "quantity": 2}]}),
            {"gross_cents": 10000, "fee_cents": 202, "net_cents": 9798},
        )
        self.assertEqual(
            settle({"priority": True, "lines": []}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 20108, "quantity": 1}]}),
            {"gross_cents": 20108, "fee_cents": 129, "net_cents": 19979},
        )

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 20107, "quantity": 1}]}),
            {"gross_cents": 20107, "fee_cents": 278, "net_cents": 19829},
        )

    def test_unsupported_currency_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_negative_or_non_int_line_values_raise_value_error(self):
        invalid_orders = [
            {"lines": [{"unit_cents": -1, "quantity": 1}]},
            {"lines": [{"unit_cents": 1, "quantity": -1}]},
            {"lines": [{"unit_cents": True, "quantity": 1}]},
            {"lines": [{"unit_cents": 1, "quantity": 1.0}]},
        ]
        for order in invalid_orders:
            with self.subTest(order=order):
                with self.assertRaisesRegex(ValueError, "invalid line"):
                    settle(order)

    def test_malformed_line_items_fail_explicitly_with_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 10}]})

    def test_does_not_import_sdk(self):
        self.assertNotIn("sdk", inspect.getsource(app.settlement))


if __name__ == "__main__":
    unittest.main()
