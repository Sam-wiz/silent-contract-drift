# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees`, and declares them in `__all__`. Callers should import from `billing` directly rather than from the submodules.

**`billing/models.py`** holds the `Invoice` dataclass (`id`, `customer`, `balance_cents`, `due`). Amounts are integer cents, never floats. `__str__` gives a readable line using `fmt` from `utils`, and `__repr__` gives an unambiguous form that shows the date as `datetime.date(...)`.

**`billing/fees.py`** implements the late-fee rules in `docs/SPEC.md` (v1.3). An invoice is late only when more than 5 days past due, the fee is 2% of the balance rounded up to the cent, the fee is capped at $40.00, and zero or negative balances never incur a fee. `is_late(invoice, as_of)` reports lateness from the due date alone, so a zero-balance invoice can be late without owing a fee. `statement_total(invoice, as_of)` returns the balance plus `late_fee`, in cents. All arithmetic is integer, and the constants are named at the top of the module.

**`billing/utils.py`** contains the formatting and date helpers. `fmt` renders cents as a dollar string, `days_between` and `parse_date` handle dates, and `parse_invoice` builds an `Invoice` from a dict, accepting the balance as an int or an integer string. It imports `Invoice` inside the function because `models` imports `fmt` from this module, so a top-level import would be circular.
