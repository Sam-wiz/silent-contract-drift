# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice`, `late_fee`, `is_late` and `statement_total` so callers can write `from billing import Invoice, late_fee`; everything else is imported from its own module.

## `billing/models.py`

Defines the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`). Money is held as integer cents, never floats. It has an explicit `__repr__` that shows every field and a `__str__` that gives a readable one-line summary using `utils.fmt`. The `utils` import is done lazily inside `__str__` to avoid a circular import.

## `billing/fees.py`

Implements the late-fee terms from `docs/SPEC.md`, which is the contract of record and is owned by the billing team. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance or when the invoice is 5 days past due or fewer. Otherwise it returns 2% of the balance, rounded up to the whole cent and capped at 4000 cents (spec v1.3). It uses integer arithmetic only. `statement_total(invoice, as_of)` is the balance plus the late fee for the days past due on that date. `is_late(invoice, as_of)` is true exactly when `late_fee` would charge a non-zero fee for that invoice on that date. Any change to the rules should start in the spec, not here.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` renders integer cents as a dollar string (e.g. `$1,234.56`, `-$0.05`). `days_between` returns whole days from one date to another. `parse_date` reads a `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or digit string and rejecting floats and bools. All functions are type-annotated, and `Invoice` is imported only for type checking at module level.
