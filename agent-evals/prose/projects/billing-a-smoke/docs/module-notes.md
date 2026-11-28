# Module notes

**`billing/__init__.py`** marks `billing` as the package and re-exports the public names `Invoice`, `is_late`, `late_fee`, and `statement_total` through `__all__`. It holds no logic. `parse_invoice` and the formatting helpers are not re-exported and are imported from `billing.utils` directly.

**`billing/models.py`** defines the `Invoice` dataclass, with fields `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a human-readable `__str__`, which formats the balance through `fmt`, and an explicit `__repr__` in constructor form. It imports `fmt` from `utils`.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)` per the late-fee terms in `docs/SPEC.md`. An invoice is charged only when it is more than 10 days past due, and the fee is 1.5% of the balance rounded up to the whole cent, capped at $25.00. A zero or negative balance incurs no fee. All arithmetic is integer, using `(balance * 15 + 999) // 1000` for the round-up. `is_late(invoice, as_of)` reports whether an invoice is more than 10 whole days past due on a given date; it looks only at dates, not the balance. `statement_total(invoice, as_of)` returns the balance plus any late fee owed on that date, in integer cents.

**`billing/utils.py`** holds the formatting and date helpers: `fmt` turns integer cents into a dollar string, `days_between` counts whole days, and `parse_date` wraps `date.fromisoformat`. `parse_invoice` builds an `Invoice` from a dict, accepting an int or integer-string balance and a strict `YYYY-MM-DD` due date, and raises `ValueError` on malformed input. It imports `Invoice` lazily, and only under `TYPE_CHECKING` for annotations, to avoid a circular import with `models`.
