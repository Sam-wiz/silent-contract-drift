# Module notes

`billing/__init__.py` is the package facade: it re-exports `Invoice` and
`late_fee`, so callers should import from `billing` rather than the
submodules.

`billing/models.py` holds the domain model `Invoice`, a dataclass with the
customer id, customer name, outstanding balance in integer cents, and the
due date. Its `__str__`/`__repr__` render a human-readable line using
`utils.fmt`.

`billing/fees.py` implements `late_fee(balance_cents, days_past_due)` —
the late-fee terms in `docs/SPEC.md`: no fee at or before 10 days past due
or on a non-positive balance; otherwise 1.5% of the balance rounded up to
the cent, capped at $25.00. It is the only place fee policy lives; the
spec is the contract.

`billing/utils.py` is a grab-bag of helpers: `fmt` formats integer cents as
a dollar string, `days_between`/`parse_date` handle dates, and
`parse_invoice` builds an `Invoice` from a CSV-style dict. It imports
`Invoice` lazily because `models.py` depends on `fmt` from here.
