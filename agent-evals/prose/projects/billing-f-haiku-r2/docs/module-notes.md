# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models`, and `is_late` and `late_fee` from `fees`, and lists them in `__all__`.

**`billing/fees.py`** holds the late-fee logic, implemented per the "Late fees" section of `docs/SPEC.md` (v1.3 terms). `is_late(invoice, as_of)` returns True when the invoice is more than 5 whole days past due on `as_of`. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance and for up to 5 days past due. Otherwise it returns 2% of the balance, rounded up to the whole cent with integer math, capped at 4000 cents ($40.00).

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a date). Its `__str__` gives a readable summary using `fmt`, and its `__repr__` gives a constructor-style string.

**`billing/utils.py`** has the formatting and date helpers. `fmt` turns cents into a dollar string, `days_between` counts whole days between two dates, and `parse_date` parses ISO dates. `parse_invoice` builds an `Invoice` from a dict and accepts an integer or integer-string `balance_cents`. It imports `Invoice` inside the function because `models` depends on `utils`.
