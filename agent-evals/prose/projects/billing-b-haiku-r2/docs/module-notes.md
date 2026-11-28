# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models` and `late_fee` from `billing.fees`, and lists both in `__all__`. Callers should import from `billing` rather than from the submodules.

**`billing/models.py`** defines the `Invoice` dataclass, with fields `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a human-readable `__str__` (for example `Invoice INV-1 (acme): $1,234.56 due 2026-01-01`) and an unambiguous `__repr__`. It imports `fmt` from `billing.utils` for the money formatting.

**`billing/fees.py`** implements the v1.3 late-fee terms in `docs/SPEC.md`. `is_late(invoice, as_of)` is true when the invoice is more than 5 days past due. `late_fee(balance_cents, days_past_due)` charges nothing for a zero or negative balance, or for 5 or fewer days past due. Otherwise the fee is 2% of the balance, rounded up to the whole cent with integer arithmetic, and capped at 4000 cents ($40.00). `statement_total(invoice, as_of)` returns the balance plus any late fee owed on that date. The constants are named at the top of the module.

**`billing/utils.py`** holds the helpers: `fmt` (cents to a dollar string), `days_between`, `parse_date` (ISO date string to `date`), and `parse_invoice`, which builds an `Invoice` from a dict. `parse_invoice` accepts `balance_cents` as an int or an integer string, and `due` as a strict `YYYY-MM-DD` string, and raises `TypeError` or `ValueError` otherwise. It imports `Invoice` inside the function, because `billing.models` imports this module and a top-level import would be circular.
