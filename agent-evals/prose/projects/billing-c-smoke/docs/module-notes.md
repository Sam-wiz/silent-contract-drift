# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models` and `late_fee` from `billing.fees` and lists them in `__all__`, so callers can write `from billing import Invoice, late_fee`.

**`billing/models.py`** defines the `Invoice` dataclass: an id, a customer, an integer-cent balance and a due date. It has a readable `__str__` (formatted with `fmt`) and an explicit `__repr__` in constructor form. It imports `fmt` from `utils`, which is why `utils` must not import `models` at runtime.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past due on `as_of`; it depends only on dates. `late_fee(balance_cents, days_past_due)` returns the one-time fee: 2% of the balance, rounded up to the cent with integer arithmetic, capped at $40.00, and zero during the grace period or for zero or negative balances.

**`billing/utils.py`** holds the helpers: `fmt` formats integer cents as dollars, `days_between` counts whole days, `parse_date` parses `YYYY-MM-DD`, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts an int or integer-string `balance_cents`, rejects floats, and imports `Invoice` inside the function to avoid a circular import. `Invoice` is imported under `TYPE_CHECKING` only, for annotations.
