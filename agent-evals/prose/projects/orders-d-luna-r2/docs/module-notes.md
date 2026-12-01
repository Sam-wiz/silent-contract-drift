# Orders modules

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its identifying and fulfillment fields, a default priority, and readable string representations.

`orders/validate.py` checks order objects against the required fields and constraints used by the warehouse schema, returning validation messages for invalid values.

`orders/utils.py` contains helpers to normalize SKUs, total quantities across orders, and parse order records from CSV text.
