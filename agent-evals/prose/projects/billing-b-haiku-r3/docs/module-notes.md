# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models` and `late_fee` from `billing.fees` and lists both in `__all__`, so callers can write `from billing import Invoice, late_fee`.

**`billing/models.py`** defines `Invoice`, a dataclass holding an id, customer, integer-cent balance and due date. Its `__str__` gives a short human-readable line and its `__repr__` gives a constructor-style form. It imports `fmt` from `billing.utils` for the money formatting.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)` per the late-fee terms in `docs/SPEC.md`. Invoices are free through day 10, zero or negative balances are free, and otherwise the fee is 1.5% rounded up to the cent and capped at $25.00. It uses integer arithmetic only and has no imports.

**`billing/utils.py`** holds the helpers: `fmt` formats integer cents as dollars, `days_between` and `parse_date` handle dates, and `parse_invoice` builds an `Invoice` from a dict with string or int `balance_cents` and a `YYYY-MM-DD` due date. It imports `Invoice` only inside `parse_invoice` (and only under `TYPE_CHECKING` for annotations) to avoid a circular import with `billing.models`.
