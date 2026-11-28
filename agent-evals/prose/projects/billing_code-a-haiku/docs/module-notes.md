# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees`, so callers can write `from billing import Invoice, late_fee`.

**`billing/models.py`** defines `Invoice`, a dataclass holding an id, customer, outstanding balance in integer cents, and due date. Its `__str__` gives a readable summary with the balance formatted as dollars, and its `__repr__` gives a constructor-style form.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)`. It applies the late-fee terms from `terms.py`: no fee within the grace period, 1.5% of the balance rounded up to the whole cent, capped at a fixed maximum, and no fee on zero or negative balances.

**`billing/terms.py`** holds the late-fee terms of record: the grace period, fee rate as a numerator and denominator, and cap. The billing team owns it, and `fees.py` reads its constants rather than copying them.

**`billing/utils.py`** holds formatting and date helpers: `fmt` renders cents as a dollar string, `days_between` counts days between two dates, `parse_date` parses an ISO date, and `parse_invoice` builds an `Invoice` from a dict with strict validation of the balance and due date.
