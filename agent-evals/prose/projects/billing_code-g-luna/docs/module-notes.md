# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` function.

`billing/models.py` defines the `Invoice` dataclass, including its identifier, customer, balance in cents, and due date. It also provides readable string and representation forms.

`billing/fees.py` calculates the one-time late fee for an outstanding invoice balance. It imports the grace period, rate, and cap from the authoritative terms module.

`billing/terms.py` records the billing team's late-fee terms, including the grace period, fee rate, maximum fee, and terms version.

`billing/utils.py` provides currency formatting, date calculations and parsing, and construction of an `Invoice` from a row of string or integer values.
