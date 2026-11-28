# Module notes

`billing/__init__.py` is the package facade: it re-exports `Invoice` and `late_fee` so callers can do `from billing import Invoice, late_fee`.

`billing/models.py` holds the domain model — a single `Invoice` dataclass with `id`, `customer`, `balance_cents` (integer cents, never floats), and `due` (a `datetime.date`). Its `__repr__` produces an eval-able form and `__str__` a human-readable line that formats the balance via `fmt()`.

`billing/fees.py` implements `late_fee(balance_cents, days_past_due)` per `docs/SPEC.md`: no fee within the 10-day grace period or for non-positive balances, otherwise 1.5% of the balance rounded up to the cent using integer math, capped at $25.00 (`LATE_FEE_CAP_CENTS`).

`billing/utils.py` is a grab-bag of helpers: `fmt()` formats integer cents as a dollar string, `days_between()` and `parse_date()` handle dates, and `parse_invoice()` builds an `Invoice` from a dict row. `Invoice` is imported lazily inside `parse_invoice` because `models.py` imports `fmt` from this module — a top-level import would be circular.
