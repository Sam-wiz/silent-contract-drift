# Module notes

Short notes on each module in `billing/`. The contract of record is `SPEC.md`; these notes describe the code, not the rules.

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`. Everything else is imported from its own module.

## `billing/models.py`

Domain models. It defines the `Invoice` dataclass: an id, a customer, a balance in integer cents, and a due date. It has an explicit `__repr__` that shows all four fields in constructor form, and a `__str__` that gives a readable line using `fmt` for the balance. It imports `fmt` from `utils.py`.

## `billing/fees.py`

Late-fee logic, implementing the "Late fees" section of `SPEC.md`. `late_fee(balance_cents, days_past_due)` returns the fee in integer cents. It is zero for a non-positive balance or when the invoice is 10 days past due or fewer. Otherwise it is 1.5% of the balance rounded up to the whole cent, capped at $25.00. It uses only integer arithmetic. If the spec's terms change, this is the module to update, together with its tests.

## `billing/utils.py`

Formatting, date and parsing helpers, all annotated and documented. `fmt` turns integer cents into a dollar string, `days_between` and `parse_date` handle dates, and `parse_invoice` builds an `Invoice` from a dict with string or int cents. It imports `Invoice` only inside `parse_invoice` (and under `TYPE_CHECKING` for annotations), because `models.py` imports this module and a top-level import would be circular.
