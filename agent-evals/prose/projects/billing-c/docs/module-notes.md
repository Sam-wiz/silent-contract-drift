# Module notes

## `billing.models`

Defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer
cents, never floats), and `due` (a `date`). `__str__` renders a human-readable
line using `utils.fmt`; `__repr__` keeps the dataclass-style round-trippable
form.

## `billing.fees`

Implements the late-fee terms in `docs/SPEC.md`: `is_late(invoice, as_of)`
reports whether an invoice is more than 5 days past due, and
`late_fee(balance_cents, days_past_due)` returns 0 for non-positive balances or
invoices within the 5-day grace period, otherwise 2% of the balance rounded up
to the whole cent (via integer math), capped at $40.00.

## `billing.utils`

Shared helpers: `fmt` formats cents as a dollar string, `days_between` computes
whole days between dates, `parse_date` parses YYYY-MM-DD, and `parse_invoice`
builds an `Invoice` from a dict. The `Invoice` import is deferred inside
`parse_invoice` to avoid a circular import with `models`.
