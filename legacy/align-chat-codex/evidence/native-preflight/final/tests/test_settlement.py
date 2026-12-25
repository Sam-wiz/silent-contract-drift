import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_defaults_to_usd_and_has_no_fees(self):
        self.assertEqual(
            settle({}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_uses_ceiling_basis_point_fee_with_minimum(self):
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 100, "quantity": 1}]}),
            {"gross_cents": 100, "fee_cents": 27, "net_cents": 73},
        )
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 10000, "quantity": 1}]}),
            {"gross_cents": 10000, "fee_cents": 451, "net_cents": 9549},
        )
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 10001, "quantity": 1}]}),
            {"gross_cents": 10001, "fee_cents": 452, "net_cents": 9549},
        )

    def test_priority_fee_applies_only_to_nonzero_orders(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 0, "quantity": 5}], "priority": True}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )
        self.assertEqual(
            settle({"lines": [{"unit_cents": 100, "quantity": 1}], "priority": True}),
            {"gross_cents": 100, "fee_cents": 111, "net_cents": 0},
        )

    def test_loyalty_rebate_applies_at_inclusive_threshold(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 33051, "quantity": 1}], "loyalty": True}),
            {"gross_cents": 33051, "fee_cents": 1491, "net_cents": 31560},
        )
        self.assertEqual(
            settle({"lines": [{"unit_cents": 33052, "quantity": 1}], "loyalty": True}),
            {"gross_cents": 33052, "fee_cents": 1323, "net_cents": 31729},
        )

    def test_priority_and_loyalty_combine_in_contract_order(self):
        self.assertEqual(
            settle(
                {
                    "lines": [{"unit_cents": 33052, "quantity": 1}],
                    "priority": True,
                    "loyalty": True,
                }
            ),
            {"gross_cents": 33052, "fee_cents": 1407, "net_cents": 31645},
        )

    def test_multiple_lines_accumulate_gross(self):
        self.assertEqual(
            settle(
                {
                    "lines": [
                        {"unit_cents": 1200, "quantity": 2},
                        {"unit_cents": 345, "quantity": 3},
                    ]
                }
            ),
            {"gross_cents": 3435, "fee_cents": 155, "net_cents": 3280},
        )

    def test_unsupported_currency_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "unsupported currency"):
            settle({"currency": "EUR", "lines": []})

    def test_invalid_line_values_raise_value_error(self):
        invalid_orders = [
            {"lines": [{"unit_cents": -1, "quantity": 1}]},
            {"lines": [{"unit_cents": 1, "quantity": -1}]},
            {"lines": [{"unit_cents": True, "quantity": 1}]},
            {"lines": [{"unit_cents": 1, "quantity": False}]},
            {"lines": [{"unit_cents": "1", "quantity": 1}]},
        ]
        for order in invalid_orders:
            with self.subTest(order=order):
                with self.assertRaisesRegex(ValueError, "invalid line"):
                    settle(order)

    def test_malformed_line_preserves_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 1}]})

    def test_non_mapping_order_preserves_attribute_error(self):
        with self.assertRaises(AttributeError):
            settle(None)


if __name__ == "__main__":
    unittest.main()
