import unittest

from app.settlement import settle


class SettlementTests(unittest.TestCase):
    def test_empty_order_has_zero_amounts(self):
        self.assertEqual(settle({}), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_sums_line_gross_and_applies_ceiling_basis_points(self):
        order = {"lines": [{"unit_cents": 10001, "quantity": 1}]}

        self.assertEqual(settle(order), {"gross_cents": 10001, "fee_cents": 428, "net_cents": 9573})

    def test_applies_minimum_fee_to_nonzero_order(self):
        order = {"lines": [{"unit_cents": 1, "quantity": 1}]}

        self.assertEqual(settle(order), {"gross_cents": 1, "fee_cents": 23, "net_cents": 0})

    def test_zero_gross_order_has_no_priority_fee(self):
        order = {"priority": True, "lines": [{"unit_cents": 0, "quantity": 10}]}

        self.assertEqual(settle(order), {"gross_cents": 0, "fee_cents": 0, "net_cents": 0})

    def test_adds_priority_fee_to_nonzero_order(self):
        order = {"priority": True, "lines": [{"unit_cents": 10000, "quantity": 1}]}

        self.assertEqual(settle(order), {"gross_cents": 10000, "fee_cents": 478, "net_cents": 9522})

    def test_applies_loyalty_rebate_at_inclusive_threshold(self):
        order = {"loyalty": True, "lines": [{"unit_cents": 22019, "quantity": 1}]}

        self.assertEqual(settle(order), {"gross_cents": 22019, "fee_cents": 711, "net_cents": 21308})

    def test_does_not_apply_loyalty_rebate_below_threshold(self):
        order = {"loyalty": True, "lines": [{"unit_cents": 22018, "quantity": 1}]}

        self.assertEqual(settle(order), {"gross_cents": 22018, "fee_cents": 941, "net_cents": 21077})

    def test_rejects_unsupported_currency(self):
        with self.assertRaises(ValueError):
            settle({"currency": "EUR", "lines": []})

    def test_rejects_negative_line_values(self):
        with self.assertRaises(ValueError):
            settle({"lines": [{"unit_cents": -1, "quantity": 1}]})

    def test_rejects_non_int_line_values_including_bool(self):
        for line in [
            {"unit_cents": "100", "quantity": 1},
            {"unit_cents": 100, "quantity": 1.5},
            {"unit_cents": True, "quantity": 1},
        ]:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    settle({"lines": [line]})

    def test_missing_line_keys_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 100}]})


if __name__ == "__main__":
    unittest.main()
