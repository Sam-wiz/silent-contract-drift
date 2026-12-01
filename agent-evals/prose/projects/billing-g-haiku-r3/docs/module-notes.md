# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models` and `late_fee` from `billing.fees`, and lists both in `__all__`. Callers can write `from billing import Invoice, late_fee` without knowing the submodule layout.

**`billing/models.py`** defines the `Invoice` dataclass, with an `id`, a `customer`, an integer `balance_cents`, and a `due` date. It adds an explicit `__repr__` and a human-readable `__str__`, the latter formatting the balance with `fmt` from `billing/utils.py`. It holds no business logic.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past its due date on `as_of`. `late_fee(balance_cents, days_past_due)` returns no fee for a balance of zero or less, or for 5 or fewer days past due. Otherwise the fee is 2% of the balance, rounded up to the whole cent with integer arithmetic, and capped at 4000 cents ($40.00). `statement_total(invoice, as_of)` returns the outstanding balance plus that late fee, in integer cents.

**`billing/utils.py`** holds the helpers: `fmt` formats integer cents as a dollar string, `days_between` returns the whole days between two dates, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a row dict. `parse_invoice` imports `Invoice` inside the function because `billing.models` imports `fmt` from this module, and a top-level import would be circular.
