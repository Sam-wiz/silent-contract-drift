import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_zero_totals(self):
        self.assertEqual(settle({}), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_zero_value_order_has_no_fees_even_with_flags(self):
        order = {
            "currency": "USD",
            "priority": True,
            "loyalty": True,
            "lines": [{"unit_cents": 0, "quantity": 3}],
        }
        self.assertEqual(settle(order), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_applies_minimum_fee_to_nonzero_order(self):
        order = {"currency": "USD", "lines": [{"unit_cents": 100, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 100, "fee_cents": 34, "net_cents": 66})

    def test_uses_ceiling_basis_point_rounding_per_order(self):
        order = {"currency": "USD", "lines": [{"unit_cents": 10001, "quantity": 1}]}
        self.assertEqual(settle(order), {"gross_cents": 10001, "fee_cents": 123, "net_cents": 9878})

    def test_sums_all_lines_before_calculating_fee(self):
        order = {
            "currency": "USD",
            "lines": [
                {"unit_cents": 2500, "quantity": 2},
                {"unit_cents": 1250, "quantity": 4},
            ],
        }
        self.assertEqual(settle(order), {"gross_cents": 10000, "fee_cents": 122, "net_cents": 9878})

    def test_priority_adds_fixed_charge_to_nonzero_orders(self):
        order = {
            "currency": "USD",
            "priority": True,
            "lines": [{"unit_cents": 10000, "quantity": 1}],
        }
        self.assertEqual(settle(order), {"gross_cents": 10000, "fee_cents": 223, "net_cents": 9777})

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        order = {
            "currency": "USD",
            "loyalty": True,
            "lines": [{"unit_cents": 20680, "quantity": 1}],
        }
        self.assertEqual(settle(order), {"gross_cents": 20680, "fee_cents": 112, "net_cents": 20568})

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        order = {
            "currency": "USD",
            "loyalty": True,
            "lines": [{"unit_cents": 20679, "quantity": 1}],
        }
        self.assertEqual(settle(order), {"gross_cents": 20679, "fee_cents": 253, "net_cents": 20426})

    def test_unsupported_currency_raises_value_error(self):
        with self.assertRaises(ValueError):
            settle({"currency": "EUR", "lines": []})

    def test_negative_line_values_raise_value_error(self):
        with self.assertRaises(ValueError):
            settle({"lines": [{"unit_cents": -1, "quantity": 1}]})
        with self.assertRaises(ValueError):
            settle({"lines": [{"unit_cents": 1, "quantity": -1}]})

    def test_non_integer_line_values_raise_value_error(self):
        with self.assertRaises(ValueError):
            settle({"lines": [{"unit_cents": 1.5, "quantity": 1}]})
        with self.assertRaises(ValueError):
            settle({"lines": [{"unit_cents": 1, "quantity": True}]})

    def test_missing_line_keys_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 1}]})

    def test_none_lines_raise_type_error(self):
        with self.assertRaises(TypeError):
            settle({"lines": None})
