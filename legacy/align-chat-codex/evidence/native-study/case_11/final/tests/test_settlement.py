import unittest

from app.settlement import settle


class SettlementTest(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_zero_totals(self):
        self.assertEqual(settle({}), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_computes_gross_fee_and_net_with_ceiling_basis_points(self):
        order = {"lines": [{"unit_cents": 1000, "quantity": 2}]}
        self.assertEqual(settle(order), {"gross_cents": 2000, "fee_cents": 63, "net_cents": 1937})

    def test_applies_minimum_fee_to_nonzero_orders(self):
        order = {"lines": [{"unit_cents": 1, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 1, "fee_cents": 19, "net_cents": 0})

    def test_priority_adds_fixed_fee_to_nonzero_orders(self):
        order = {"priority": True, "lines": [{"unit_cents": 1000, "quantity": 2}]}
        self.assertEqual(settle(order), {"gross_cents": 2000, "fee_cents": 131, "net_cents": 1869})

    def test_priority_does_not_add_fee_to_zero_value_orders(self):
        order = {"priority": True, "lines": [{"unit_cents": 0, "quantity": 4}]}
        self.assertEqual(settle(order), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        order = {"loyalty": True, "lines": [{"unit_cents": 29706, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 29706, "fee_cents": 810, "net_cents": 28896})

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        order = {"loyalty": True, "lines": [{"unit_cents": 29705, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 29705, "fee_cents": 933, "net_cents": 28772})

    def test_priority_and_loyalty_combine_for_eligible_orders(self):
        order = {"priority": True, "loyalty": True, "lines": [{"unit_cents": 29706, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 29706, "fee_cents": 878, "net_cents": 28828})

    def test_rejects_unsupported_currency(self):
        with self.assertRaises(ValueError):
            settle({"currency": "EUR", "lines": []})

    def test_rejects_negative_line_values(self):
        for line in [{"unit_cents": -1, "quantity": 1}, {"unit_cents": 1, "quantity": -1}]:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    settle({"lines": [line]})

    def test_rejects_non_integer_line_values(self):
        for line in [
            {"unit_cents": 1.5, "quantity": 1},
            {"unit_cents": 1, "quantity": "2"},
            {"unit_cents": True, "quantity": 1},
        ]:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    settle({"lines": [line]})

    def test_missing_line_fields_raise_key_error(self):
        for line in [{"quantity": 1}, {"unit_cents": 1}]:
            with self.subTest(line=line):
                with self.assertRaises(KeyError):
                    settle({"lines": [line]})
