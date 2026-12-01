# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `is_late`, `late_fee` and `statement_total` from `fees` as the public API, and nothing else.

**`billing/models.py`** defines `Invoice`, a dataclass holding an id, customer, balance in integer cents, and due date. It has a human-readable `__str__` (formatted via `utils.fmt`) and an explicit `__repr__` that shows the constructor form.

**`billing/terms.py`** holds the late-fee terms of record, owned by the billing team. It sets the terms version (currently 1.3), the grace period (5 days; an invoice is late only when it is more than 5 days past due), the fee rate (2/100, i.e. 2%), and the cap (4000 cents). Engineering implements these terms exactly and should not change them without the billing team.

**`billing/fees.py`** implements `is_late(invoice, as_of)`, which is true when the invoice is more than `GRACE_DAYS` past due on `as_of` and depends only on dates. It also implements `late_fee(balance_cents, days_past_due)`, and `statement_total(invoice, as_of)`, which returns the balance plus the late fee owed on that date. `late_fee` returns 0 for non-positive balances or invoices within the grace period. Otherwise it charges the fee rate rounded up to the whole cent, capped at `CAP_CENTS`. It imports all its constants from `terms.py` rather than duplicating them.

**`billing/utils.py`** contains helpers: `fmt` (cents to a dollar string), `days_between`, `parse_date` (YYYY-MM-DD to `date`), and `parse_invoice` (a dict row to an `Invoice`). `parse_invoice` imports `Invoice` inside the function because `models.py` depends on this module, so a top-level import would be circular.
