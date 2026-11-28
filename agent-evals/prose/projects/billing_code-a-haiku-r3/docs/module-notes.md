# billing module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees` and lists them in `__all__`, so callers can write `from billing import Invoice, late_fee`. It contains no logic of its own.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)`, the one-time late fee in integer cents. It takes its constants from `terms.py` and returns 0 for a zero or negative balance, or when the invoice is not more than `GRACE_DAYS` past due. Otherwise it charges `FEE_RATE` of the balance, rounded up to the whole cent, capped at `CAP_CENTS`. It also provides `is_late(invoice, as_of)`, which is True when the invoice is more than `GRACE_DAYS` past its due date on `as_of`, regardless of balance. It also provides `statement_total(invoice, as_of)`, the balance plus any late fee owed on that date. The rules are documented in `terms.py`, and this module must match them.

**`billing/models.py`** defines the `Invoice` dataclass with `id`, `customer`, `balance_cents` and `due` fields. It adds a human-readable `__str__` that uses `utils.fmt` for the amount, and an explicit `__repr__` in constructor form. It imports `fmt` from `utils`, so `utils` must not import `models` at module level.

**`billing/terms.py`** holds the late-fee terms of record, owned by the billing team and not by engineering. It sets `TERMS_VERSION` (currently "1.3"), `GRACE_DAYS` (5), the fee rate as the fraction `FEE_RATE_NUM / FEE_RATE_DEN` (2/100, or 2%) and `CAP_CENTS` (4,000). Change it only when the billing team changes the terms, and keep `fees.py` in step.

**`billing/utils.py`** provides formatting and date helpers. `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, and `parse_date` parses YYYY-MM-DD. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or integer string and rejecting a `due` that is not YYYY-MM-DD. All functions are type-annotated and documented.
