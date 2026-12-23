import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_has_no_fee(self):
        self.assertEqual(
            settle({}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_nonzero_order_uses_minimum_fee(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 100, "quantity": 3}]}),
            {"gross_cents": 300, "fee_cents": 7, "net_cents": 293},
        )

    def test_rate_fee_uses_ceiling_rounding(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 319, "quantity": 1}]}),
            {"gross_cents": 319, "fee_cents": 8, "net_cents": 311},
        )

    def test_priority_fee_applies_only_to_nonzero_orders(self):
        self.assertEqual(
            settle({"priority": True}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 100, "quantity": 3}]}),
            {"gross_cents": 300, "fee_cents": 129, "net_cents": 171},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 29683, "quantity": 1}]}),
            {"gross_cents": 29683, "fee_cents": 654, "net_cents": 29029},
        )
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 29684, "quantity": 1}]}),
            {"gross_cents": 29684, "fee_cents": 443, "net_cents": 29241},
        )

    def test_priority_and_loyalty_combine_in_sdk_order(self):
        self.assertEqual(
            settle(
                {
                    "priority": True,
                    "loyalty": True,
                    "lines": [{"unit_cents": 29684, "quantity": 1}],
                }
            ),
            {"gross_cents": 29684, "fee_cents": 565, "net_cents": 29119},
        )

    def test_rejects_unsupported_currency(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR"})

    def test_rejects_negative_or_non_int_line_values(self):
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"lines": [{"unit_cents": -1, "quantity": 1}]})
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"lines": [{"unit_cents": True, "quantity": 1}]})
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"lines": [{"unit_cents": 100, "quantity": 1.0}]})

    def test_missing_line_keys_raise_key_error_like_sdk(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 100}]})
