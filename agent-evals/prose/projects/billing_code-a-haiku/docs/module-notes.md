# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`, and its `__all__` defines that public surface.

**`billing/models.py`** holds the domain model, a single `Invoice` dataclass with an id, customer, integer-cents balance, and due date. It defines a human-readable `__str__` and an explicit `__repr__`, and it imports `fmt` from `utils.py` for money formatting.

**`billing/terms.py`** is the late-fee terms of record: the 10-day grace period, the 1.5% fee rate as an integer fraction, the 2500-cent cap, and the terms version. The billing team owns this module and changes it when the terms change; engineering should not edit it to match code.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)` directly from `terms.py`, importing its constants rather than duplicating them. It returns zero inside the grace period or for a non-positive balance, otherwise the fee rounded up to the whole cent and capped.

**`billing/utils.py`** contains the stateless helpers: `fmt` for dollar strings from cents, `days_between`, `parse_date` for ISO dates, and `parse_invoice`, which builds an `Invoice` from a dict. `parse_invoice` imports `Invoice` lazily because `models.py` depends on this module and a top-level import would be circular.
