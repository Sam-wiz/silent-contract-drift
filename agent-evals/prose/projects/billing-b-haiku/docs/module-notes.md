# Module notes

## `billing/__init__.py`

The package entry point. It re-exports `Invoice` from `billing.models` and `is_late`, `late_fee`, and `statement_total` from `billing.fees` and lists them in `__all__`, so callers can write `from billing import Invoice, is_late, late_fee, statement_total`.

## `billing/models.py`

Holds the `Invoice` dataclass: an id, a customer, an integer `balance_cents`, and a due date. `__str__` gives a readable one-line summary with the balance formatted by `fmt`, and `__repr__` gives an explicit form that matches the dataclass-generated repr. It imports `fmt` from `billing.utils`.

## `billing/fees.py`

Implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past its due date on `as_of`; it depends only on dates. `late_fee(balance_cents, days_past_due)` returns the one-time fee in integer cents. It returns 0 for a zero or negative balance and for up to 5 days past due. Otherwise it charges 2% of the balance, rounded up to the whole cent, capped at $40.00. `statement_total(invoice, as_of)` returns the balance plus that late fee for the days past due on `as_of`. The grace period, rate, and cap are module constants, and the arithmetic avoids floats.

## `billing/utils.py`

Formatting and date helpers. `fmt` turns cents into a dollar string such as `"$1,234.56"`. `days_between` returns the whole days from one date to another, and `parse_date` parses a `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or an integer string. It imports `Invoice` inside the function because `models` already imports from this module.
