# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/fees.py` implements the late-fee terms in `docs/SPEC.md`, using integer cents and applying the grace period, upward rounding, and fee cap.

`billing/models.py` defines the `Invoice` dataclass with its identifying, customer, balance, and due-date fields, plus readable string and debug representations.

`billing/utils.py` contains helpers for formatting cents, calculating whole-day differences, parsing ISO dates, and building an `Invoice` from a row of values.
