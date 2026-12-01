# Module notes

Short descriptions of each module in `billing/`. The contract lives in `docs/SPEC.md`.

## `billing/__init__.py`

Package entry point. It re-exports `Invoice`, `is_late`, `late_fee` and `statement_total` and lists them in `__all__`, so callers can write `from billing import Invoice, is_late, late_fee, statement_total`.

## `billing/models.py`

Domain models. It defines the `Invoice` dataclass with an id, customer, balance in integer cents, and due date. It adds a human-readable `__str__` and an unambiguous `__repr__`. It imports `fmt` from `utils.py` for the money formatting.

## `billing/fees.py`

Late-fee logic, implementing the "Late fees" terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past its due date on `as_of`; it depends only on dates, not the balance. `late_fee(balance_cents, days_past_due)` returns the one-time fee in integer cents. It returns 0 for a zero or negative balance and for up to 5 days past due. Otherwise it charges 2% of the balance, rounded up to the cent, capped at 4000 cents ($40.00). `statement_total(invoice, as_of)` returns the balance plus `late_fee` on that balance, with days past due = `as_of` minus the due date. All arithmetic is integer; the module has no floats.

## `billing/utils.py`

Formatting and date helpers. `fmt` turns integer cents into a dollar string such as `$1,234.56`. `days_between` returns whole days between two dates. `parse_date` parses a `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or an integer string. It imports `Invoice` locally to avoid a circular import with `models.py`.
