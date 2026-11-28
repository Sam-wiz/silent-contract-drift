# Module notes

Short notes on each module in `billing/`. The contract of record is
`docs/SPEC.md`; these notes describe the code, not the rules.

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can
write `from billing import Invoice, late_fee`.

## `billing/models.py`

Holds the `Invoice` dataclass: `id`, `customer`, `balance_cents` (integer
cents) and `due` (a `date`). It defines an explicit `__repr__` (constructor
form) and a readable `__str__` that formats the balance with `fmt`.

## `billing/fees.py`

Implements the late-fee terms in `docs/SPEC.md` (currently v1.3). `late_fee(balance_cents,
days_past_due)` returns 0 for a zero or negative balance or when the invoice
is 5 days past due or fewer. Otherwise it returns 2% of the balance rounded
up to the whole cent, capped at $40.00. `is_late(invoice, as_of)` is True when
the invoice is more than 5 days past its due date on `as_of` (dates only; the
balance is not considered). Both use integer arithmetic only. If the spec's
late-fee terms change, this module must change to match.

## `billing/utils.py`

Formatting and parsing helpers: `fmt` renders integer cents as a dollar
string, `days_between` returns whole days between two dates, `parse_date`
reads a YYYY-MM-DD string, and `parse_invoice` builds an `Invoice` from a dict
(rejecting float balances). It imports `Invoice` lazily because `models.py`
imports `fmt` from here.
