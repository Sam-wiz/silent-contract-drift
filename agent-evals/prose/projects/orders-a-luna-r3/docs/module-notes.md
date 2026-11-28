# `orders` module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its fields and readable string and representation formats.

`orders/utils.py` contains order helpers for normalizing SKUs, summing order quantities, and parsing orders from CSV text.

`orders/validate.py` validates an order against the constraints in `db/schema.sql` by attempting an insert using SQLite and returning any constraint error.
