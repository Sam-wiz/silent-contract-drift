# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice`, `is_late` and `late_fee` and defines `__all__` with those three names, so `from billing import Invoice, is_late, late_fee` is the public surface.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a human-readable `__str__` (for example `INV-1 (acme): $1,234.56 due 2026-01-01`) and an unambiguous `__repr__`. It imports `fmt` from `utils`.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)` per the late-fee terms in `docs/SPEC.md`: a 10-day grace period, a 1.5% fee rounded up to the cent, a $25.00 cap, and no fee for zero or negative balances. All arithmetic is integer; the constants are `GRACE_DAYS`, `RATE_NUMERATOR`/`RATE_DENOMINATOR` and `CAP_CENTS`. `is_late(invoice, as_of)` returns True when more than `GRACE_DAYS` whole days have passed since the due date; it depends only on dates, not on the balance.

**`billing/utils.py`** holds formatting and date helpers: `fmt` (integer cents to a dollar string), `days_between`, `parse_date` (ISO `YYYY-MM-DD` to `date`) and `parse_invoice` (builds an `Invoice` from a dict, accepting string or int balances). `Invoice` is imported inside `parse_invoice` and under `TYPE_CHECKING` to avoid a circular import with `models`.
