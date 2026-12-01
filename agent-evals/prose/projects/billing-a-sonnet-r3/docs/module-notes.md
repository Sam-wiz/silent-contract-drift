# Module notes

## `billing/__init__.py`

The package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`; everything else is imported from its own module.

## `billing/models.py`

Defines the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`). The balance is integer cents, never a float. It has an explicit `__str__` (a readable line using `fmt` for the amount) and `__repr__` (constructor-style).

## `billing/fees.py`

Implements the late-fee terms of `docs/SPEC.md` in `late_fee(balance_cents, days_past_due)`. An invoice is late only when more than 10 days past due; the fee is 1.5% of the balance, rounded up to the whole cent with integer arithmetic, capped at $25.00, and never charged on a zero or negative balance. The spec is the contract: change the spec first, then this module.

## `billing/utils.py`

Formatting and parsing helpers: `fmt` (cents to a dollar string such as `$1,234.56`), `days_between`, `parse_date` (`YYYY-MM-DD`), and `parse_invoice`, which builds an `Invoice` from a dict. `parse_invoice` accepts `balance_cents` as an int or digit string and rejects floats. It imports `Invoice` lazily because `models.py` imports this module.
