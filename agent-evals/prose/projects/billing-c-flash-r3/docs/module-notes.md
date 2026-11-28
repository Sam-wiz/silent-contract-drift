# Module notes

## `billing/__init__.py`

Package entry point. Re-exports the two public names — `Invoice` from `models` and `late_fee` from `fees` — via `__all__`, so callers can do `from billing import Invoice, late_fee`. It contains no logic of its own.

## `billing/models.py`

Domain models. Defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents, never floats), and `due` (a `datetime.date`). Custom `__repr__`/`__str__` render the invoice for logs and statements, reusing `fmt` from `utils` for the balance.

## `billing/fees.py`

Late-fee logic, the only place billing rules live in code. `is_late(invoice, as_of)` reports whether an invoice is more than 5 days past due; `late_fee(balance_cents, days_past_due)` implements `docs/SPEC.md`: no fee within the 5-day grace period or on non-positive balances; otherwise 2% of the balance rounded up to the cent, capped at $40.00 (`LATE_FEE_CAP_CENTS`); `statement_total(invoice, as_of)` returns the balance plus any fee owed on a date. All arithmetic is integer cents.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` renders cents as `$1,234.56`; `days_between` and `parse_date` handle date math and ISO parsing; `parse_invoice` builds an `Invoice` from a dict (importing `Invoice` locally to avoid a circular import, since `models` imports `fmt` from here).
