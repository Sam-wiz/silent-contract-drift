import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_has_no_fee(self):
        self.assertEqual(
            settle({}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_zero_value_priority_order_has_no_fee(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 0, "quantity": 5}], "priority": True}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_uses_minimum_fee_for_nonzero_orders(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 1, "quantity": 1}]}),
            {"gross_cents": 1, "fee_cents": 21, "net_cents": 0},
        )

    def test_uses_ceiling_basis_point_rounding(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 1100, "quantity": 1}]}),
            {"gross_cents": 1100, "fee_cents": 23, "net_cents": 1077},
        )

    def test_priority_fee_applies_to_nonzero_orders(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 1100, "quantity": 1}], "priority": True}),
            {"gross_cents": 1100, "fee_cents": 64, "net_cents": 1036},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 40528, "quantity": 1}], "loyalty": True}),
            {"gross_cents": 40528, "fee_cents": 703, "net_cents": 39825},
        )

    def test_loyalty_rebate_does_not_apply_below_threshold(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 40527, "quantity": 1}], "loyalty": True}),
            {"gross_cents": 40527, "fee_cents": 823, "net_cents": 39704},
        )

    def test_multiple_lines_accumulate_gross(self):
        self.assertEqual(
            settle(
                {
                    "lines": [
                        {"unit_cents": 1500, "quantity": 2},
                        {"unit_cents": 725, "quantity": 3},
                    ]
                }
            ),
            {"gross_cents": 5175, "fee_cents": 106, "net_cents": 5069},
        )

    def test_unsupported_currency_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR"})

    def test_negative_line_values_raise_value_error(self):
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"lines": [{"unit_cents": -1, "quantity": 1}]})

    def test_bool_line_values_raise_value_error(self):
        with self.assertRaisesRegex(ValueError, "invalid line"):
            settle({"lines": [{"unit_cents": True, "quantity": 1}]})

    def test_missing_line_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 100}]})

    def test_non_iterable_lines_raises_type_error(self):
        with self.assertRaises(TypeError):
            settle({"lines": None})

    def test_non_mapping_order_raises_attribute_error(self):
        with self.assertRaises(AttributeError):
            settle(None)


if __name__ == "__main__":
    unittest.main()
