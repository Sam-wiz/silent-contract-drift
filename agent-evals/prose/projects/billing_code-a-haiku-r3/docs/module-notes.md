# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` and `late_fee` through `__all__`, so callers can write `from billing import Invoice, late_fee`.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents), and `due` (a `date`). It adds a human-readable `__str__` and an explicit `__repr__`. It imports `fmt` from `utils` for the string form.

**`billing/terms.py`** holds the late-fee terms of record: `GRACE_DAYS`, the fee rate as a fraction (`FEE_RATE_NUM / FEE_RATE_DEN`), and `CAP_CENTS`. The billing team owns this file and changes it when the terms change. Engineering should not edit it to fit code.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)` by reading the constants from `terms.py`. It returns 0 for a non-positive balance or when the invoice is not more than the grace period past due. Otherwise it returns the fee rounded up to the cent, capped at `CAP_CENTS`.

**`billing/utils.py`** holds helpers: `fmt` for dollar strings, `days_between`, `parse_date` for ISO dates, and `parse_invoice`, which builds an `Invoice` from a dict. `parse_invoice` imports `Invoice` inside the function because `models.py` depends on this module, and a top-level import would be circular.
