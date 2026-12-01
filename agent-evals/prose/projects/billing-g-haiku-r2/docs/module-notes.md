# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `is_late`, `late_fee` and `statement_total` from `fees`, and defines `__all__` to match, so callers can write `from billing import Invoice, is_late, late_fee, statement_total`.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It overrides `__repr__` to show all fields and `__str__` to give a readable one-line summary with the balance formatted by `fmt`.

**`billing/fees.py`** implements the late-fee rules from `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past its due date on `as_of`. `late_fee(balance_cents, days_past_due)` charges 2% of the balance for a late invoice, rounded up to the cent, capped at $40.00, and zero for zero or negative balances. `statement_total(invoice, as_of)` returns the balance plus that fee as of a date. It uses integer arithmetic only.

**`billing/utils.py`** holds helpers. `fmt` turns integer cents into a dollar string, `days_between` returns whole days between two dates, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or an integer string. It imports `Invoice` inside the function because `models` depends on `utils`.
