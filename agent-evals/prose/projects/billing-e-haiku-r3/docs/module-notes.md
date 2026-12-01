# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models`, and `is_late`, `late_fee` and `statement_total` from `fees`, and defines `__all__` to list those four names as the public API.

**`billing/models.py`** holds the domain model. `Invoice` is a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a date). It defines a human-readable `__str__` that uses `fmt` for the amount, and an unambiguous `__repr__`. It imports `fmt` from `utils`.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past its due date on `as_of`. `late_fee(balance_cents, days_past_due)` returns the fee in cents: zero for a zero or negative balance or for 5 or fewer days past due, otherwise 2% of the balance rounded up to the cent and capped at $40.00. It uses integer arithmetic only. `statement_total(invoice, as_of)` returns the balance plus the late fee on that balance as of `as_of`, in cents.

**`billing/utils.py`** has formatting and date helpers. `fmt` renders cents as a dollar string, `days_between` returns the whole-day difference between two dates, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or an integer string. It imports `Invoice` lazily inside `parse_invoice` to avoid a circular import with `models`.
