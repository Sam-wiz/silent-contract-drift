# Module notes

## billing/models.py

Domain models. Defines `Invoice`, a dataclass holding `id`, `customer`,
`balance_cents` (integer cents, never floats), and `due` (a `datetime.date`).
It also provides a debugging `__repr__` and a human-readable `__str__`.

## billing/fees.py

Late-fee logic. `late_fee(balance_cents, days_past_due)` implements the
late-fee terms in `docs/SPEC.md`: no fee within the 5-day grace period or
on non-positive balances; otherwise 2% of the outstanding balance rounded
up to the whole cent and capped at $40.00 (4000 cents). `is_late(invoice,
as_of)` reports whether an invoice is more than 5 days past due on a given
date. All arithmetic is integer math to avoid float rounding.

## billing/utils.py

Formatting and parsing helpers. `fmt` renders integer cents as a dollar
string, `days_between` returns whole days between two dates, `parse_date`
parses ISO `YYYY-MM-DD` strings, and `parse_invoice` builds an `Invoice`
from a dict (accepting `balance_cents` as string or int).

## billing/__init__.py

Package entry point. Re-exports `Invoice` and `late_fee` so callers can use
`from billing import Invoice, late_fee`.
