# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models`, and `is_late`, `late_fee` and `statement_total` from `fees`, and declares them in `__all__`. Callers should import from `billing` directly rather than from the submodules.

**`billing/fees.py`** holds the late-fee rules from `docs/SPEC.md`. `is_late(invoice, as_of)` is True when the invoice is more than 10 whole days past due on `as_of`, regardless of balance. `statement_total(invoice, as_of)` is the balance plus any late fee owed on that date. `late_fee(balance_cents, days_past_due)` returns the fee in integer cents: zero for a balance of zero or less, or for 10 days or fewer past due, and otherwise 1.5% of the balance rounded up to the cent and capped at 2,500 cents. The rule constants are module-level names, so the spec's numbers are visible in one place.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` and `due`. It adds a readable `__str__` (for example `Invoice INV-1 for acme: $10.00 due 2026-01-01`) and an explicit `__repr__` that lists every field. It is the only domain type in the package.

**`billing/utils.py`** holds the helpers: `fmt` formats integer cents as a dollar string, `days_between` returns whole days between two dates, `parse_date` parses `YYYY-MM-DD`, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts integer or integer-string cents, rejects decimal money strings, and requires strict `YYYY-MM-DD` dates. It imports `Invoice` lazily to avoid a circular import, since `models` imports this module.
