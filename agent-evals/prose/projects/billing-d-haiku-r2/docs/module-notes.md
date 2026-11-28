# Module notes

`billing/__init__.py` is the package entry point. It re-exports `Invoice` and `late_fee` and declares them in `__all__`, so callers can write `from billing import Invoice, late_fee` without knowing the submodule layout.

`billing/models.py` holds the `Invoice` dataclass (id, customer, integer-cent balance, due date). It defines a human-readable `__str__` that formats the balance with `fmt`, and an explicit `__repr__` that shows every field. It imports `fmt` from `utils`, which is why `utils` must not import `models` at module level.

`billing/fees.py` implements the late-fee terms in `docs/SPEC.md` (v1.3). `late_fee(balance_cents, days_past_due)` returns the fee: it starts only after a 5-day grace period, is 2% of the balance rounded up to the cent, is capped at $40.00, and is zero for non-positive balances. All arithmetic is integer, using ceiling division. `is_late(invoice, as_of)` reports whether an invoice is more than 5 days past due on a given date; it depends only on dates, not on the balance. `statement_total(invoice, as_of)` returns the balance plus any late fee owed on that date.

`billing/utils.py` contains the helpers: `fmt` (integer cents to a dollar string), `days_between`, `parse_date` (strict ISO date parsing), and `parse_invoice`, which builds an `Invoice` from a dict. `parse_invoice` accepts integer or integer-string balances, rejects decimal money strings, and requires `YYYY-MM-DD` dates. It imports `Invoice` inside the function body to avoid a circular import, and uses a `TYPE_CHECKING` import for the return annotation.
