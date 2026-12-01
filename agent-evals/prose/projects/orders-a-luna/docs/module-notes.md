# `orders` module notes

`orders/__init__.py` exposes the package's main public interface: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its order fields and readable string representations.

`orders/utils.py` contains helper functions for normalizing SKUs, summing order quantities, and parsing orders from CSV text.

`orders/validate.py` checks an order against the constraints in `db/schema.sql` and returns any SQLite constraint errors.
