# Module notes

**`billing/__init__.py`** marks the directory as the `billing` package and re-exports the public API: `Invoice` (from `models`) and `late_fee` (from `fees`), listed in `__all__`. Callers can write `from billing import Invoice, late_fee` without knowing the submodule layout.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)`, the one-time late fee in integer cents. It returns 0 for a zero or negative balance and for any invoice not more than `GRACE_DAYS` past due. Otherwise it charges `FEE_RATE` of the balance, rounded up to the whole cent, and caps the result at `CAP_CENTS`. It also provides `is_late(invoice, as_of)`, which is True when the invoice has a positive balance and is more than `GRACE_DAYS` past due on `as_of`. It also provides `statement_total(invoice, as_of)`, the amount owed on a date: the balance plus the late fee when the invoice is late, otherwise the balance unchanged. It takes all its constants from `terms.py`, so the fee rules have one source of truth.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a human-readable `__str__` (formatted through `fmt`) and an unambiguous constructor-style `__repr__`. It is the only domain type in the package.

**`billing/terms.py`** holds the late-fee terms of record, owned by the billing team: `GRACE_DAYS`, the fee rate as a fraction (`FEE_RATE_NUM / FEE_RATE_DEN`, currently 2/100 for 2%), `CAP_CENTS`, and `TERMS_VERSION` (currently 1.3, which also changed the grace period to 5 days and the cap to 4000 cents). It contains constants only, and engineering changes it only when the billing team changes the terms. The module docstring states the rules in prose.

**`billing/utils.py`** provides general helpers: `fmt` (integer cents to a dollar string), `days_between`, `parse_date` (ISO `YYYY-MM-DD`), and `parse_invoice`, which builds an `Invoice` from a dict and validates the balance and due date. `parse_invoice` imports `Invoice` inside the function because `models.py` imports `fmt` from this module, which would otherwise be a circular import.
