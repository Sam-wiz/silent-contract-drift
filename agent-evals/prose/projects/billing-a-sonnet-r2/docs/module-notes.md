# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`; everything else is imported from its own module.

## `billing/models.py`

Holds the domain model, currently just the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`). The balance is integer cents, never a float. `Invoice` has a hand-written `__repr__` showing all fields and a readable `__str__` that formats the balance with `utils.fmt`.

## `billing/fees.py`

Implements the late-fee terms in `docs/SPEC.md`, which is the contract and is owned by the billing team. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance or when the invoice is 10 days past due or fewer. Otherwise it returns 1.5% of the balance rounded up to the whole cent, capped at 2500 cents ($25.00). It uses integer math only. If the spec changes, change this module to match.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, `parse_date` reads a YYYY-MM-DD string, and `parse_invoice` builds an `Invoice` from a dict (such as a CSV row). `parse_invoice` accepts an int or digit-string balance and rejects floats. It imports `Invoice` inside the function because `models.py` imports this module.
