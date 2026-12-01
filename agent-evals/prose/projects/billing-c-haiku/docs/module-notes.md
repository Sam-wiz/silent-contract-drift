# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` from `billing.models` and `is_late`, `late_fee` and `statement_total` from `billing.fees` and lists them in `__all__`, so callers can import them directly from `billing`.

## `billing/models.py`

Holds the domain model. `Invoice` is a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a date). It adds a human-readable `__str__`, which formats the balance with `fmt`, and an explicit `__repr__` in constructor form.

## `billing/fees.py`

Late-fee logic that implements the late-fee terms in `docs/SPEC.md`. `is_late(invoice, as_of)` is True when the invoice is more than 5 days past its due date on `as_of`. `late_fee(balance_cents, days_past_due)` returns the fee in cents: nothing for a balance of zero or less or for 5 days or fewer past due, otherwise 2% of the balance rounded up to the cent and capped at $40.00. It uses integer arithmetic only. `statement_total(invoice, as_of)` returns what the customer owes on `as_of` in cents: the balance plus `late_fee` for the days past due.

## `billing/utils.py`

Formatting and date helpers. `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, and `parse_date` parses `YYYY-MM-DD`. `parse_invoice` builds an `Invoice` from a dict row; it imports `Invoice` inside the function to avoid a circular import with `models.py`.
