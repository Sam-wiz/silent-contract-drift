"""Smoke check: totals work. Not a rules verifier."""
from inventory import Lot, on_hand_total

assert on_hand_total([Lot("l1", "SKU", 4, "2030-01-01")], "SKU") == 4
print("check ok")
