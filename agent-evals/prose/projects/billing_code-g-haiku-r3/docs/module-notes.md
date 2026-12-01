# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models` and `late_fee` from `billing.fees`, and declares them in `__all__`, so callers can write `from billing import Invoice, late_fee`.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)`, which returns the one-time late fee in integer cents. It returns 0 unless the invoice is more than `GRACE_DAYS` past due or the balance is positive. Otherwise it takes `FEE_RATE` of the balance, rounds up to the whole cent with integer math, and caps the result at `CAP_CENTS`. All constants come from `billing/terms.py`.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a human-readable `__str__` (using `fmt`) and an unambiguous constructor-style `__repr__`.

**`billing/terms.py`** holds the late-fee terms of record: `TERMS_VERSION`, `GRACE_DAYS`, the fee rate as a numerator and denominator, and `CAP_CENTS`. The billing team owns this module and changes it when the terms change; engineering should implement it, not edit it. `fees.py` must match it exactly.

**`billing/utils.py`** holds shared helpers: `fmt` formats cents as a dollar string, `days_between` returns the whole days between two dates, `parse_date` parses a `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict. It imports `Invoice` only inside `parse_invoice` (and under `TYPE_CHECKING` for annotations) because `models.py` imports `fmt` from here, so a top-level import would be circular.
