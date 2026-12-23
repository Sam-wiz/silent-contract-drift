import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_has_no_fee(self):
        self.assertEqual(settle({}), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_computes_gross_fee_and_net_with_ceiling_rounding(self):
        order = {"currency": "USD", "lines": [{"unit_cents": 1000, "quantity": 3}]}
        self.assertEqual(settle(order), {"gross_cents": 3000, "fee_cents": 86, "net_cents": 2914})

    def test_applies_minimum_fee_to_nonzero_orders(self):
        order = {"lines": [{"unit_cents": 1, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 1, "fee_cents": 36, "net_cents": 0})

    def test_priority_fee_applies_only_to_nonzero_orders(self):
        self.assertEqual(settle({"priority": True}), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})
        order = {"priority": True, "lines": [{"unit_cents": 1000, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 1000, "fee_cents": 159, "net_cents": 841})

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        order = {"loyalty": True, "lines": [{"unit_cents": 25805, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 25805, "fee_cents": 543, "net_cents": 25262})

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        order = {"loyalty": True, "lines": [{"unit_cents": 25804, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 25804, "fee_cents": 733, "net_cents": 25071})

    def test_unsupported_currency_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_negative_or_non_integer_line_values_raise_value_error(self):
        bad_orders = [
            {"lines": [{"unit_cents": -1, "quantity": 1}]},
            {"lines": [{"unit_cents": 1, "quantity": -1}]},
            {"lines": [{"unit_cents": 1.5, "quantity": 1}]},
            {"lines": [{"unit_cents": True, "quantity": 1}]},
        ]
        for order in bad_orders:
            with self.subTest(order=order):
                with self.assertRaisesRegex(ValueError, "invalid line"):
                    settle(order)

    def test_missing_line_keys_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 100}]})


if __name__ == "__main__":
    unittest.main()
