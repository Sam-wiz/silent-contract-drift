# `orders` module notes

`orders/__init__.py` exposes the package's main public interface: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, which stores an order's ID, SKU, quantity, region, and priority, and provides readable string representations.

`orders/utils.py` contains helpers to normalize SKUs, total quantities across orders, and parse CSV text into `Order` objects.

`orders/validate.py` checks an order's constrained fields against the warehouse SQLite schema and returns human-readable errors for fields that violate its constraints.
