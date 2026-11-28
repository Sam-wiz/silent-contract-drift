# Module notes

**`billing/__init__.py`** exports the package's public surface: `Invoice` from `models`, and `is_late`, `late_fee` and `statement_total` from `fees`. Callers should import from `billing` rather than from the submodules.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It has a human-readable `__str__` that formats the balance through `utils.fmt`, and an explicit `__repr__` that shows every field.

**`billing/fees.py`** implements `is_late(invoice, as_of)`, which is true only when the invoice is more than `GRACE_DAYS` past due on that date, `late_fee(balance_cents, days_past_due)`, and `statement_total(invoice, as_of)`, which returns the balance plus any late fee owed on that date. The fee is `FEE_RATE_NUM / FEE_RATE_DEN` of the balance (2% at terms v1.3), rounded up to the whole cent with integer arithmetic, capped at `CAP_CENTS`, and zero for a zero or negative balance. All constants come from `terms.py`, so this module should not hard-code any rule.

**`billing/terms.py`** is the late-fee terms of record. The billing team owns it, and engineering changes only follow changes to it. It holds `TERMS_VERSION`, `GRACE_DAYS`, the fee rate as a numerator and denominator, and `CAP_CENTS`.

**`billing/utils.py`** holds formatting and date helpers: `fmt` renders cents as a dollar string, `days_between` counts whole days, `parse_date` reads an ISO date, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` imports `Invoice` inside the function, because `models` imports `fmt` from this module and a top-level import would be circular.
