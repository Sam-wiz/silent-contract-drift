# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` from `models` and `is_late`, `late_fee` and `statement_total` from `fees`, so callers can write `from billing import Invoice, statement_total`. The public surface is whatever is listed in `__all__`.

## `billing/models.py`

Holds the `Invoice` dataclass: `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It defines `__str__`, which gives a readable line with the balance formatted by `fmt`, and `__repr__`, which spells out the fields. It depends on `utils` for formatting only.

## `billing/fees.py`

Implements the late-fee rules from `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past due on `as_of`. `late_fee(balance_cents, days_past_due)` returns no fee for balances of zero or less, or for invoices up to 5 days past due. Otherwise the fee is 2% of the balance rounded up to the whole cent, capped at $40.00. `statement_total(invoice, as_of)` returns the balance plus that late fee, in integer cents. All arithmetic is integer cents. The spec is the contract; this module should change only when the spec does.

## `billing/utils.py`

Shared helpers. `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, and `parse_date` reads `YYYY-MM-DD`. `parse_cents` accepts an int or an integer string and rejects floats and decimal strings. `parse_invoice` builds an `Invoice` from a dict row; it imports `Invoice` inside the function to avoid a circular import with `models`.
