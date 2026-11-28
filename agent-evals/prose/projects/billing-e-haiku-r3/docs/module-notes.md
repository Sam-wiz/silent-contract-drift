# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models` and `late_fee` from `billing.fees`, so callers can write `from billing import Invoice, late_fee`.

**`billing/models.py`** defines the `Invoice` dataclass (id, customer, integer-cent balance, due date). It overrides `__str__` to give a readable summary using `fmt` from `utils`, and `__repr__` to give an unambiguous form. Money is stored as integer cents, never floats.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past due on `as_of`. `late_fee(balance_cents, days_past_due)` charges 2% of the balance, rounded up to the cent and capped at $40.00, only when more than 5 days past due. Zero or negative balances incur no fee.

**`billing/utils.py`** holds the helpers: `fmt` formats cents as a dollar string, `days_between` counts whole days, `parse_date` parses YYYY-MM-DD, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts the balance as an int or integer string and rejects floats, bools and malformed dates. It imports `Invoice` inside the function to avoid a circular import with `models`.
