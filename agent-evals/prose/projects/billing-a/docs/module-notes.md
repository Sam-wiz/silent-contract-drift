# Module notes

## `billing/models.py`

Defines `Invoice`, the single domain type of the service: an id, a customer
name, an outstanding `balance_cents` (integer cents, per the spec's money
invariant), and a `due` date. It is a plain dataclass with `__str__` giving a
human-readable one-liner (`INV-1 (acme): $10.00 due 2026-01-01`) and `__repr__`
showing the constructor form for debugging.

## `billing/fees.py`

Implements `late_fee(balance_cents, days_past_due)`, the late-fee terms from
`docs/SPEC.md`. An invoice more than 10 days past due incurs a one-time fee of
1.5% of the outstanding balance, rounded up to the whole cent and capped at
$25.00; invoices within the grace period or with a zero/negative balance owe
nothing. All arithmetic is integer cents — `(balance * 15 + 999) // 1000` —
matching the spec's "never floats" invariant.

## `billing/utils.py`

Formatting and date helpers shared by the rest of the package: `fmt` renders
integer cents as a dollar string, `days_between` computes whole-day differences
between dates (the spec's "days past due" measure), `parse_date` parses
YYYY-MM-DD strings, and `parse_invoice` builds an `Invoice` from a dict of raw
values. The `Invoice` import in `parse_invoice` is function-local to avoid a
circular import with `models.py`.
