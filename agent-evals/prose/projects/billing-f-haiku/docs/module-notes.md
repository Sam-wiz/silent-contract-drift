# Module notes

**`billing/__init__.py`** marks `billing` as a package and sets its public surface. It re-exports `Invoice` from `billing.models` and `late_fee` from `billing.fees`, so callers can write `from billing import Invoice, late_fee`.

**`billing/fees.py`** holds the late-fee logic from the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past due on `as_of`, regardless of balance. `late_fee(balance_cents, days_past_due)` returns the fee in integer cents: nothing for a zero or negative balance or for up to 5 days past due, otherwise 2% of the balance rounded up to the cent and capped at $40.00. `statement_total(invoice, as_of)` is the balance plus that late fee for the days past due on `as_of`.

**`billing/models.py`** defines the `Invoice` dataclass with `id`, `customer`, `balance_cents` and `due`. Its `__str__` gives a readable one-line summary with the amount formatted by `fmt`, and its `__repr__` gives an explicit constructor-style form. It imports `fmt` from `billing.utils`.

**`billing/utils.py`** holds the formatting and date helpers: `fmt` turns integer cents into a dollar string, `days_between` and `parse_date` handle dates, and `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or a whole-cent string and `due` as `YYYY-MM-DD`. `Invoice` is imported only for type checking and inside `parse_invoice`, because `models.py` imports this module and a top-level import would be circular.
