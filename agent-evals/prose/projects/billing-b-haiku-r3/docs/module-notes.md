# Module notes

Short notes on each module in `billing/`. The contract is `docs/SPEC.md`.

**`billing/__init__.py`** re-exports the public API: `Invoice` from `models` and `late_fee` from `fees`, listed in `__all__`. Importing `billing` gives you those two names and nothing else.

**`billing/models.py`** defines `Invoice`, a dataclass holding an id, customer, integer-cent balance, and due date. Its `__str__` gives a readable summary with the balance formatted by `fmt`, and its `__repr__` gives the constructor-style form with exact field values. It imports `fmt` from `utils`.

**`billing/fees.py`** implements `late_fee(balance_cents, days_past_due)` from the late-fee terms in `docs/SPEC.md`. It returns 0 for a zero or negative balance and for 10 days or fewer past due. Otherwise it returns 1.5% of the balance, rounded up to the whole cent with integer math, capped at 2500 cents ($25.00). The day count is passed in by the caller, so the module does not compute dates itself.

**`billing/utils.py`** holds the helpers: `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, `parse_date` parses a `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts `balance_cents` as an int or a whole-cent string and rejects decimal strings, and it requires `due` in strict `YYYY-MM-DD` form. It imports `Invoice` inside the function, because `models` imports this module and a top-level import would be circular.
