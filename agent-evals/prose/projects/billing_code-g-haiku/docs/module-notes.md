# billing module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees` and lists both in `__all__`, so callers can write `from billing import Invoice, late_fee` without knowing the submodule layout.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It overrides `__str__` to give a readable line using `fmt` from `utils`, and `__repr__` to give an unambiguous dataclass-style form for debugging.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)`, the one-time late fee in integer cents. It follows the rules in `terms.py` exactly: no fee unless the invoice is more than `GRACE_DAYS` past due, no fee on a zero or negative balance, a fee of `FEE_RATE` rounded up to the whole cent, and a cap at `CAP_CENTS`. It reads the constants through the `terms` module at call time. It also provides `is_late(invoice, as_of)`, which is true when the invoice is more than `GRACE_DAYS` past due on `as_of`; it depends on dates only, not the balance.

**`billing/terms.py`** holds the late-fee terms of record: the grace period, the fee rate as a numerator and denominator, the cap, and a version string. The billing team owns this file and edits it when the terms change; engineering should change `fees.py`, not this file, to follow a term change.

**`billing/utils.py`** provides helpers: `fmt` formats integer cents as a dollar string, `days_between` counts whole days between two dates, `parse_date` parses an ISO date, and `parse_invoice` builds an `Invoice` from a mapping with string or integer balances and a strict `YYYY-MM-DD` due date. It imports `Invoice` lazily inside `parse_invoice` to avoid a circular import with `models`.
