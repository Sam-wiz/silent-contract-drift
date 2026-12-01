# Module notes

**`billing/__init__.py`** — The package entry point. It re-exports `Invoice` from `billing.models`, and `is_late`, `late_fee` and `statement_total` from `billing.fees`, so callers can write `from billing import Invoice, is_late, late_fee, statement_total`.

**`billing/models.py`** — Defines the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`). It adds a human-readable `__str__` that formats the balance with `fmt`, and an explicit `__repr__` in dataclass style.

**`billing/fees.py`** — Implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is true when the invoice is more than 5 days past its due date on `as_of`. `late_fee(balance_cents, days_past_due)` charges 2% of the balance, rounded up to the cent, capped at $40.00, with no fee during the 5-day grace period or for non-positive balances. `statement_total(invoice, as_of)` is the balance plus the late fee owed on `as_of`. All arithmetic is integer cents.

**`billing/utils.py`** — Formatting and date helpers. `fmt` renders integer cents as a dollar string, `days_between` and `parse_date` handle date arithmetic and ISO parsing, and `parse_invoice` builds an `Invoice` from a dict. It imports `Invoice` lazily inside `parse_invoice` to avoid a circular import with `models.py`.
