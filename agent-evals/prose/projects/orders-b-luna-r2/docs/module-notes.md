# Orders module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its fields, default priority, and readable string representations.

`orders/utils.py` contains small helpers to normalize SKUs, total quantities across orders, and parse order records from CSV text.

`orders/validate.py` checks an order against the warehouse schema by inserting it into an in-memory SQLite database and returns any resulting constraint errors.
