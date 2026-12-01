# billing module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees` and lists them in `__all__`, so callers can write `from billing import Invoice, late_fee`.

**`billing/models.py`** defines `Invoice`, a dataclass holding `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a human-readable `__str__` that uses `fmt` for the balance, and an unambiguous `__repr__` that shows every field.

**`billing/fees.py`** implements `is_late(invoice, as_of)`, which is True when the invoice is more than `GRACE_DAYS` past its due date on `as_of`, and `late_fee(balance_cents, days_past_due)`. The fee is returned in integer cents: zero for a zero or negative balance or when the invoice is not more than `GRACE_DAYS` past due, otherwise `FEE_RATE` of the balance rounded up to the cent and capped at `CAP_CENTS`. It takes its constants from `terms.py` and must match those terms exactly.

**`billing/terms.py`** holds the late-fee terms of record: `GRACE_DAYS`, the fee rate as a numerator and denominator, `CAP_CENTS`, and `TERMS_VERSION`. The billing team owns this module, and engineering changes should follow it rather than edit it.

**`billing/utils.py`** contains the helpers: `fmt` (cents to a dollar string), `days_between`, `parse_date` (ISO `YYYY-MM-DD` to `date`) and `parse_invoice` (a row dict to an `Invoice`). It imports `Invoice` only under `TYPE_CHECKING` and inside `parse_invoice`, because `models.py` imports this module and a top-level import would be circular.
