# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees`, so callers can write `from billing import Invoice, late_fee`.

**`billing/models.py`** defines `Invoice`, a dataclass holding an id, customer name, balance in integer cents, and due date. It has a human-readable `__str__` that uses `fmt` from `utils`, and an explicit `__repr__` in constructor form.

**`billing/fees.py`** implements `late_fee`, which follows the late-fee terms in `docs/SPEC.md`. There is no fee within 10 days of the due date; after that the fee is 1.5% of the balance, rounded up to the cent, capped at $25.00. All arithmetic is in integer cents.

**`billing/utils.py`** holds helpers: `fmt` formats cents as a dollar string, `days_between` and `parse_date` handle dates, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` imports `Invoice` inside the function, because `models` imports this module and a top-level import would be circular.
