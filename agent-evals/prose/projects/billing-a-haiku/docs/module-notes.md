# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees` through `__all__`, so callers can write `from billing import Invoice, late_fee`.

**`billing/models.py`** defines the `Invoice` dataclass: an id, customer, integer `balance_cents`, and `due` date. Its `__str__` gives a readable line with the balance formatted by `fmt`, and its `__repr__` gives a dataclass-style representation.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)` per the "Late fees" section of `docs/SPEC.md`. An invoice is late only when more than 10 days past due, the fee is 1.5% of the balance rounded up to the cent, the fee is capped at $25.00, and zero or negative balances incur no fee. All arithmetic is integer cents.

**`billing/utils.py`** holds helpers: `fmt` turns cents into a dollar string, `days_between` returns the whole days between two dates, `parse_date` reads an ISO date, and `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or digit string and rejecting decimals. It imports `Invoice` inside `parse_invoice` to avoid a circular import with `models`.
