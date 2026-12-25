import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_defaults_to_usd_and_calculates_minimum_fee(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 1000, "quantity": 1}]}),
            {"gross_cents": 1000, "fee_cents": 33, "net_cents": 967},
        )

    def test_uses_ceiling_basis_point_rounding_above_minimum(self):
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 1900, "quantity": 1}]}),
            {"gross_cents": 1900, "fee_cents": 35, "net_cents": 1865},
        )

    def test_zero_gross_has_no_fee_even_with_priority_and_loyalty(self):
        self.assertEqual(
            settle(
                {
                    "currency": "USD",
                    "lines": [{"unit_cents": 0, "quantity": 10}],
                    "priority": True,
                    "loyalty": True,
                }
            ),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_priority_adds_fixed_fee_to_nonzero_order(self):
        self.assertEqual(
            settle(
                {
                    "currency": "USD",
                    "lines": [{"unit_cents": 1000, "quantity": 1}],
                    "priority": True,
                }
            ),
            {"gross_cents": 1000, "fee_cents": 94, "net_cents": 906},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle(
                {
                    "currency": "USD",
                    "lines": [{"unit_cents": 38007, "quantity": 1}],
                    "loyalty": True,
                }
            ),
            {"gross_cents": 38007, "fee_cents": 531, "net_cents": 37476},
        )

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        self.assertEqual(
            settle(
                {
                    "currency": "USD",
                    "lines": [{"unit_cents": 38006, "quantity": 1}],
                    "loyalty": True,
                }
            ),
            {"gross_cents": 38006, "fee_cents": 681, "net_cents": 37325},
        )

    def test_net_cents_never_goes_below_zero(self):
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 1, "quantity": 1}]}),
            {"gross_cents": 1, "fee_cents": 33, "net_cents": 0},
        )

    def test_unsupported_currency_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": [{"unit_cents": 1000, "quantity": 1}]})

    def test_negative_or_non_integer_line_values_raise_value_error(self):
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
            settle({"lines": [{"unit_cents": 1000}]})

    def test_missing_lines_defaults_to_empty_order(self):
        self.assertEqual(settle({"currency": "USD"}), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})


if __name__ == "__main__":
    unittest.main()
