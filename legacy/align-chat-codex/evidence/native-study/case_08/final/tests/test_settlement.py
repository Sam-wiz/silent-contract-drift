import unittest

from app.settlement import settle


class SettlementTest(unittest.TestCase):
    def test_empty_order_has_no_fee(self):
        self.assertEqual(
            settle({"currency": "USD", "lines": []}),
            {"gross_cents": 0, "fee_cents": 0, "net_cents": 0},
        )

    def test_missing_currency_defaults_to_usd(self):
        self.assertEqual(
            settle({"lines": [{"unit_cents": 100, "quantity": 2}]}),
            {"gross_cents": 200, "fee_cents": 8, "net_cents": 192},
        )

    def test_applies_ceiling_basis_point_fee(self):
        self.assertEqual(
            settle({"currency": "USD", "lines": [{"unit_cents": 503, "quantity": 1}]}),
            {"gross_cents": 503, "fee_cents": 11, "net_cents": 492},
        )

    def test_applies_priority_fee_to_nonzero_orders(self):
        self.assertEqual(
            settle(
                {
                    "currency": "USD",
                    "priority": True,
                    "lines": [{"unit_cents": 1000, "quantity": 1}],
                }
            ),
            {"gross_cents": 1000, "fee_cents": 64, "net_cents": 936},
        )

    def test_applies_loyalty_rebate_at_inclusive_threshold(self):
        self.assertEqual(
            settle(
                {
                    "currency": "USD",
                    "loyalty": True,
                    "lines": [{"unit_cents": 34018, "quantity": 1}],
                }
            ),
            {"gross_cents": 34018, "fee_cents": 435, "net_cents": 33583},
        )

    def test_rejects_unsupported_currency(self):
        with self.assertRaises(ValueError):
            settle({"currency": "EUR", "lines": []})

    def test_rejects_malformed_line_values(self):
        invalid_orders = [
            {"lines": [{"unit_cents": -1, "quantity": 1}]},
            {"lines": [{"unit_cents": 1, "quantity": -1}]},
            {"lines": [{"unit_cents": True, "quantity": 1}]},
            {"lines": [{"unit_cents": 1, "quantity": 1.0}]},
        ]
        for order in invalid_orders:
            with self.subTest(order=order):
                with self.assertRaises(ValueError):
                    settle(order)

    def test_missing_line_keys_raise_key_error(self):
        with self.assertRaises(KeyError):
            settle({"lines": [{"unit_cents": 1}]})
