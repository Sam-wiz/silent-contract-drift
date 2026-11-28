# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` and `late_fee` through `__all__`, so callers can write `from billing import Invoice, late_fee` without knowing the submodule layout.

**`billing/models.py`** defines `Invoice`, a dataclass holding the invoice id, customer, balance in integer cents, and due date. It adds a human-readable `__str__` that formats the balance with `fmt`, and an explicit `__repr__` that mirrors the dataclass default layout.

**`billing/fees.py`** implements `late_fee`, the late-fee rule from `docs/SPEC.md`. Invoices are late only after a 10-day grace period. The fee is 1.5% of the balance, rounded up to the cent with integer arithmetic, and capped at $25.00. Zero or negative balances incur no fee.

**`billing/utils.py`** holds the helpers: `fmt` for formatting cent amounts as dollar strings, `days_between` and `parse_date` for date arithmetic and ISO parsing, and `parse_invoice`, which builds an `Invoice` from a dict row. It imports `Invoice` only under `TYPE_CHECKING` and inside `parse_invoice` to avoid a circular import with `models.py`.
