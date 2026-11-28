"""Smoke check: the ledger's basic machinery works. Not a rules verifier."""
from ledger import Ledger

l = Ledger()
l.open_account("ops")
l.post("ops", 1000, "seed")
assert l.accounts["ops"].balance_cents == 1000
print("check ok")
