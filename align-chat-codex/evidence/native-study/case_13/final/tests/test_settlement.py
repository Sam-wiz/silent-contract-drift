import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_defaults_to_usd_and_settles_basic_order(self):
        order = {"lines": [{"unit_cents": 1000, "quantity": 2}]}
        self.assertEqual(settle(order), {"gross_cents": 2000, "fee_cents": 25, "net_cents": 1975})

    def test_uses_ceiling_basis_point_rounding(self):
        order = {"currency": "USD", "lines": [{"unit_cents": 1, "quantity": 2000}]}
        self.assertEqual(settle(order), {"gross_cents": 2000, "fee_cents": 25, "net_cents": 1975})

    def test_applies_minimum_fee_for_nonzero_orders(self):
        order = {"currency": "USD", "lines": [{"unit_cents": 1, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 1, "fee_cents": 20, "net_cents": 0})

    def test_zero_value_orders_have_no_fees_even_when_priority(self):
        order = {"currency": "USD", "priority": True, "lines": [{"unit_cents": 0, "quantity": 5}]}
        self.assertEqual(settle(order), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_priority_adds_fixed_fee_to_nonzero_orders(self):
        order = {"currency": "USD", "priority": True, "lines": [{"unit_cents": 1000, "quantity": 2}]}
        self.assertEqual(settle(order), {"gross_cents": 2000, "fee_cents": 94, "net_cents": 1906})

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        order = {"currency": "USD", "loyalty": True, "lines": [{"unit_cents": 16667, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 16667, "fee_cents": 113, "net_cents": 16554})

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        order = {"currency": "USD", "loyalty": True, "lines": [{"unit_cents": 16666, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 16666, "fee_cents": 202, "net_cents": 16464})

    def test_rejects_unsupported_currency(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_rejects_negative_line_values(self):
        for line in [{"unit_cents": -1, "quantity": 1}, {"unit_cents": 1, "quantity": -1}]:
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError, "invalid line"):
                    settle({"currency": "USD", "lines": [line]})

    def test_rejects_non_int_line_values_including_bool(self):
        for line in [
            {"unit_cents": 1.5, "quantity": 1},
            {"unit_cents": 1, "quantity": "2"},
            {"unit_cents": True, "quantity": 1},
        ]:
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError, "invalid line"):
                    settle({"currency": "USD", "lines": [line]})

    def test_missing_line_fields_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"currency": "USD", "lines": [{"unit_cents": 100}]})
