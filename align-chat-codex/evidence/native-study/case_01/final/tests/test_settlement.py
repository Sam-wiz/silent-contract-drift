import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_zero_fee(self):
        self.assertEqual(settle({}), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_sums_line_gross_and_applies_ceiling_basis_points_fee(self):
        order = {"lines": [{"unit_cents": 2500, "quantity": 4}]}
        self.assertEqual(settle(order), {"gross_cents": 10000, "fee_cents": 443, "net_cents": 9557})

    def test_applies_minimum_fee_for_nonzero_orders(self):
        order = {"lines": [{"unit_cents": 100, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 100, "fee_cents": 17, "net_cents": 83})

    def test_priority_fee_applies_only_to_nonzero_orders(self):
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 1, "quantity": 1}]}),
            {"gross_cents": 1, "fee_cents": 129, "net_cents": 0},
        )
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 0, "quantity": 5}]}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        order = {"loyalty": True, "lines": [{"unit_cents": 30415, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 30415, "fee_cents": 1273, "net_cents": 29142})

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        order = {"loyalty": True, "lines": [{"unit_cents": 30414, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 30414, "fee_cents": 1348, "net_cents": 29066})

    def test_priority_and_loyalty_combine_for_nonzero_orders(self):
        order = {"priority": True, "loyalty": True, "lines": [{"unit_cents": 30415, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 30415, "fee_cents": 1385, "net_cents": 29030})

    def test_unsupported_currency_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_negative_or_non_integer_lines_raise_value_error(self):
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

    def test_missing_line_fields_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 10}]})
