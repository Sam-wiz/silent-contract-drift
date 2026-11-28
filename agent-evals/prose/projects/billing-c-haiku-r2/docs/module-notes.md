# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models`, and `is_late`, `late_fee` and `statement_total` from `billing.fees`, and lists them in `__all__`. Callers can import them directly from `billing`.

**`billing/models.py`** defines `Invoice`, a dataclass holding an invoice `id`, `customer`, `balance_cents` (integer cents) and `due` date. It adds a human-readable `__str__` that formats the balance with `fmt`, and an unambiguous `__repr__`.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past due on `as_of`, ignoring balance. `late_fee(balance_cents, days_past_due)` charges nothing within the grace period. Otherwise the fee is 2% of the balance, rounded up to the cent with integer arithmetic, and capped at $40.00. Zero or negative balances pay no fee. `statement_total(invoice, as_of)` returns the balance plus that late fee, in integer cents, as of a date.

**`billing/utils.py`** holds the helpers: `fmt` formats integer cents as a dollar string, `days_between` returns the whole days between two dates, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a row mapping. `parse_invoice` imports `Invoice` at call time, and the type-only import sits under `TYPE_CHECKING`, which avoids a circular import with `models.py`.
