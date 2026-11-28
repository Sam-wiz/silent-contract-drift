# billing module notes

**`billing/__init__.py`** marks `billing` as a package and re-exports `Invoice` and `late_fee` through `__all__`, so callers can write `from billing import Invoice, late_fee`.

**`billing/fees.py`** implements `is_late(invoice, as_of)`, which is True when the invoice is more than `GRACE_DAYS` past its due date on `as_of`, and `late_fee(balance_cents, days_past_due)`. It returns 0 for a zero or negative balance and for any invoice not more than `GRACE_DAYS` past due. Otherwise it charges `FEE_RATE` of the balance, rounded up to the whole cent with integer arithmetic, capped at `CAP_CENTS`. It reads all constants from `terms.py` rather than hard-coding them.

**`billing/models.py`** defines the `Invoice` dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It overrides `__str__` for a readable summary and `__repr__` for an unambiguous form. It imports `fmt` from `utils.py` for the money formatting.

**`billing/terms.py`** holds the late-fee terms of record: `TERMS_VERSION`, `GRACE_DAYS`, the fee rate as a numerator and denominator (currently 2/100 under v1.3), and `CAP_CENTS`. The billing team owns this file. Engineering changes to fee behaviour should come through it, and `fees.py` must match it exactly.

**`billing/utils.py`** provides `fmt` (cents to a dollar string), `days_between`, `parse_date` (ISO date string to `date`), and `parse_invoice` (dict to `Invoice`). `parse_invoice` imports `Invoice` inside the function because `models.py` imports from this module, and a top-level import would be circular.
