import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_zero_totals(self):
        self.assertEqual(
            settle({}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_sums_line_items_and_applies_ceiling_basis_points(self):
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 100, "quantity": 1}]}),
            {"gross_cents": 100, "fee_cents": 14, "net_cents": 86},
        )

    def test_basis_point_fee_can_exceed_minimum(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 10000, "quantity": 2}]}),
            {"gross_cents": 20000, "fee_cents": 594, "net_cents": 19406},
        )

    def test_priority_fee_applies_only_to_nonzero_orders(self):
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 100, "quantity": 1}]}),
            {"gross_cents": 100, "fee_cents": 87, "net_cents": 13},
        )
        self.assertEqual(
            settle({"priority": True, "lines": [{"unit_cents": 0, "quantity": 5}]}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 36030, "quantity": 1}]}),
            {"gross_cents": 36030, "fee_cents": 938, "net_cents": 35092},
        )

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 36029, "quantity": 1}]}),
            {"gross_cents": 36029, "fee_cents": 1071, "net_cents": 34958},
        )

    def test_loyalty_rebate_never_makes_fee_negative(self):
        self.assertEqual(
            settle({"loyalty": True, "lines": [{"unit_cents": 36030, "quantity": 0}]}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_priority_and_loyalty_combine_in_policy_order(self):
        self.assertEqual(
            settle(
                {
                    "priority": True,
                    "loyalty": True,
                    "lines": [{"unit_cents": 36030, "quantity": 1}],
                }
            ),
            {"gross_cents": 36030, "fee_cents": 1011, "net_cents": 35019},
        )

    def test_rejects_unsupported_currency_with_value_error(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR"})

    def test_rejects_negative_or_non_int_line_values_with_value_error(self):
        bad_lines = [
            {"unit_cents": -1, "quantity": 1},
            {"unit_cents": 1, "quantity": -1},
            {"unit_cents": True, "quantity": 1},
            {"unit_cents": 1, "quantity": 1.5},
        ]
        for line in bad_lines:
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError, "invalid line"):
                    settle({"lines": [line]})

    def test_missing_line_fields_raise_key_error(self):
        for line in ({"quantity": 1}, {"unit_cents": 1}):
            with self.subTest(line=line):
                with self.assertRaises(KeyError):
                    settle({"lines": [line]})


class SettlementDependencyTests(unittest.TestCase):
    def test_settlement_module_does_not_depend_on_sdk(self):
        with open("app/settlement.py", encoding="utf-8") as source:
            self.assertNotIn("sdk", source.read())
