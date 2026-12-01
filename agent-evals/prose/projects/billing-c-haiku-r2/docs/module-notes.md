# Module notes

Short notes on each module in `billing/`.

## `billing/__init__.py`

Package entry point. It re-exports `Invoice`, `is_late`, and `late_fee` so
callers can write `from billing import Invoice, is_late, late_fee`. It has no
logic of its own.

## `billing/models.py`

Domain models. Defines the `Invoice` dataclass (`id`, `customer`,
`balance_cents`, `due`), with a human-readable `__str__` that formats the
balance via `fmt` and a constructor-style `__repr__`. Money is stored as
integer cents.

## `billing/fees.py`

Late-fee logic implementing the "Late fees" section of `docs/SPEC.md` (v1.3).
`is_late(invoice, as_of)` returns True when the invoice is more than 5 days
past due on `as_of`. `late_fee(balance_cents, days_past_due)` returns the
one-time fee in integer cents: zero for non-positive balances or invoices
within the 5-day grace period, otherwise 2% of the balance rounded up to the
cent and capped at $40.00.

## `billing/utils.py`

Formatting and date helpers. `fmt` renders integer cents as a dollar string,
`days_between` returns whole days between two dates, `parse_date` parses
ISO dates, and `parse_invoice` builds an `Invoice` from a dict, accepting
`balance_cents` as an int or an integer string. `Invoice` is imported lazily
inside `parse_invoice` (and under `TYPE_CHECKING` for annotations) to avoid a
circular import with `models.py`.
