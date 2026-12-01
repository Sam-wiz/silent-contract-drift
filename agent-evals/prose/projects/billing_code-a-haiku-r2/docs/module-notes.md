# Module notes

**`billing/__init__.py`** — The package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees` as the public API, listed in `__all__`.

**`billing/models.py`** — Defines the `Invoice` dataclass (id, customer, balance in integer cents, due date). It has a readable `__str__` that formats the balance with `fmt`, and an explicit `__repr__` that shows the constructor call.

**`billing/fees.py`** — Implements `late_fee(balance_cents, days_past_due)`. An invoice is late only when it is more than `GRACE_DAYS` past due. The fee is the rate in `terms.py` (currently 2%) of the balance, rounded up to the whole cent and capped at `CAP_CENTS`. Zero or negative balances incur no fee. All constants come from `terms.py`.

**`billing/terms.py`** — The late-fee terms of record, owned by the billing team. It holds the terms version, grace period, fee rate as a numerator/denominator pair, and cap. Engineering should change behaviour here only when the billing team changes the terms.

**`billing/utils.py`** — Formatting and date helpers: `fmt` (cents to a dollar string), `days_between`, `parse_date` (ISO date string to `date`), and `parse_invoice` (builds an `Invoice` from a dict, accepting a string or int balance). `parse_invoice` imports `Invoice` inside the function to avoid a circular import with `models`.
