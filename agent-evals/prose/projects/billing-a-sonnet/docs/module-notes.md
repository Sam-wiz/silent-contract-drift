# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`; those two names are the package's public API (`__all__`).

## `billing/models.py`

Holds the domain model. `Invoice` is a dataclass with an id, customer, `balance_cents` (integer cents) and a `due` date. It defines a human-readable `__str__` (using `fmt` for the balance) and an explicit `__repr__`. It imports `fmt` from `utils.py`, which is why `utils.py` imports `Invoice` lazily.

## `billing/fees.py`

Implements the late-fee terms of `docs/SPEC.md`, which the billing team owns and which this module must match exactly. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance or at most 10 days past due. Otherwise it returns 1.5% of the balance, rounded up to the whole cent and capped at $25.00. It uses integer arithmetic only, with no floats.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` renders integer cents as a dollar string, `days_between` returns whole days between two dates, `parse_date` reads YYYY-MM-DD, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts an int or digit-string `balance_cents` and rejects floats.
