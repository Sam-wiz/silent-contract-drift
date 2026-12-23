import unittest

from app.settlement import settle


class SettlementTest(unittest.TestCase):
    def test_empty_and_zero_value_orders_have_no_fee(self):
        self.assertEqual(
            settle({"currency": "USD"}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )
        self.assertEqual(
            settle(
                {
                    "currency": "USD",
                    "priority": True,
                    "loyalty": True,
                    "lines": [{"unit_cents": 0, "quantity": 5}],
                }
            ),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_uses_ceiling_basis_point_rounding(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 333, "quantity": 3}]}),
            {"gross_cents": 999, "fee_cents": 28, "net_cents": 971},
        )
        self.assertEqual(
            settle({"lines": [{"unit_cents": 5000, "quantity": 2}]}),
            {"gross_cents": 10000, "fee_cents": 244, "net_cents": 9756},
        )

    def test_priority_adds_fee_only_for_nonzero_orders(self):
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 5000, "quantity": 2}]}),
            {"gross_cents": 10000, "fee_cents": 379, "net_cents": 9621},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 32170, "quantity": 1}]}),
            {"gross_cents": 32170, "fee_cents": 785, "net_cents": 31385},
        )
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 32171, "quantity": 1}]}),
            {"gross_cents": 32171, "fee_cents": 704, "net_cents": 31467},
        )

    def test_fees_and_net_never_go_negative(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 1, "quantity": 1}]}),
            {"gross_cents": 1, "fee_cents": 28, "net_cents": 0},
        )

    def test_rejects_unsupported_currency(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_rejects_negative_or_non_int_line_values(self):
        for line in (
            {"unit_cents": -1, "quantity": 1},
            {"unit_cents": 1, "quantity": -1},
            {"unit_cents": True, "quantity": 1},
            {"unit_cents": 1, "quantity": False},
            {"unit_cents": "1", "quantity": 1},
        ):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError, "invalid line"):
                    settle({"lines": [line]})

    def test_missing_line_keys_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 1}]})
