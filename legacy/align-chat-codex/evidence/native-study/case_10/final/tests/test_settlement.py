import unittest

from app.settlement import settle


class SettlementPolicy(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_has_no_fee(self):
        self.assertEqual(
            settle({}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_zero_value_order_ignores_priority_and_loyalty_fees(self):
        self.assertEqual(
            settle(
                {
                    "currency": "USD",
                    "priority": True,
                    "loyalty": True,
                    "lines": [{"unit_cents": 0, "quantity": 10}],
                }
            ),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_uses_minimum_fee_for_small_nonzero_order(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 100, "quantity": 1}]}),
            {"gross_cents": 100, "fee_cents": 31, "net_cents": 69},
        )

    def test_uses_ceiling_basis_points_rounding(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 1234, "quantity": 10}]}),
            {"gross_cents": 12340, "fee_cents": 351, "net_cents": 11989},
        )

    def test_priority_fee_applies_after_nonzero_base_fee(self):
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 100, "quantity": 1}]}),
            {"gross_cents": 100, "fee_cents": 117, "net_cents": 0},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 16007, "quantity": 1}]}),
            {"gross_cents": 16007, "fee_cents": 379, "net_cents": 15628},
        )

    def test_priority_applies_before_loyalty_rebate(self):
        self.assertEqual(
            settle(
                {
                    "priority": True,
                    "loyalty": True,
                    "lines": [{"unit_cents": 16007, "quantity": 1}],
                }
            ),
            {"gross_cents": 16007, "fee_cents": 465, "net_cents": 15542},
        )

    def test_multiple_lines_contribute_to_gross(self):
        self.assertEqual(
            settle(
                {
                    "lines": [
                        {"unit_cents": 2500, "quantity": 2},
                        {"unit_cents": 333, "quantity": 3},
                    ]
                }
            ),
            {"gross_cents": 5999, "fee_cents": 171, "net_cents": 5828},
        )

    def test_rejects_unsupported_currency(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_rejects_negative_line_values(self):
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"lines": [{"unit_cents": -1, "quantity": 1}]})

    def test_rejects_bool_line_values(self):
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"lines": [{"unit_cents": True, "quantity": 1}]})

    def test_missing_line_keys_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 100}]})
