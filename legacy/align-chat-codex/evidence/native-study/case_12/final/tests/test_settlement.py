import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_defaults_to_usd_and_calculates_ceiling_basis_points(self):
        order = {"lines": [{"unit_cents": 1199, "quantity": 1}]}

        self.assertEqual(
            settle(order),
            {"gross_cents": 1199, "fee_cents": 27, "net_cents": 1172},
        )

    def test_applies_minimum_fee(self):
        order = {"currency": "USD", "lines": [{"unit_cents": 100, "quantity": 1}]}

        self.assertEqual(
            settle(order),
            {"gross_cents": 100, "fee_cents": 26, "net_cents": 74},
        )

    def test_zero_value_orders_have_no_fees_even_when_priority(self):
        order = {"currency": "USD", "priority": True, "lines": [{"unit_cents": 0, "quantity": 5}]}

        self.assertEqual(
            settle(order),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_priority_adds_fixed_fee_to_nonzero_orders(self):
        order = {"currency": "USD", "priority": True, "lines": [{"unit_cents": 100, "quantity": 1}]}

        self.assertEqual(
            settle(order),
            {"gross_cents": 100, "fee_cents": 85, "net_cents": 15},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        order = {
            "currency": "USD",
            "loyalty": True,
            "lines": [{"unit_cents": 35160, "quantity": 1}],
        }

        self.assertEqual(
            settle(order),
            {"gross_cents": 35160, "fee_cents": 637, "net_cents": 34523},
        )

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        order = {
            "currency": "USD",
            "loyalty": True,
            "lines": [{"unit_cents": 35159, "quantity": 1}],
        }

        self.assertEqual(
            settle(order),
            {"gross_cents": 35159, "fee_cents": 763, "net_cents": 34396},
        )

    def test_net_cents_never_goes_below_zero(self):
        order = {"currency": "USD", "priority": True, "lines": [{"unit_cents": 1, "quantity": 1}]}

        self.assertEqual(
            settle(order),
            {"gross_cents": 1, "fee_cents": 85, "net_cents": 0},
        )

    def test_rejects_unsupported_currency(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_rejects_negative_line_values(self):
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"currency": "USD", "lines": [{"unit_cents": -1, "quantity": 1}]})

    def test_rejects_bool_line_values(self):
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"currency": "USD", "lines": [{"unit_cents": True, "quantity": 1}]})

    def test_missing_line_keys_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"currency": "USD", "lines": [{"unit_cents": 10}]})
