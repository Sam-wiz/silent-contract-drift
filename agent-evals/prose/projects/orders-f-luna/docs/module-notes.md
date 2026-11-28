# `orders` module notes

`orders/__init__.py` exposes the package's main API: the `Order` model and `validate_order` function, so callers can import them directly from `orders`.

`orders/models.py` defines the `Order` dataclass, which stores an order's ID, SKU, quantity, region, and optional priority, and provides readable string representations.

`orders/utils.py` contains helper functions to normalize SKUs, total units across orders, and parse CSV text with the expected order header into `Order` objects.

`orders/validate.py` checks an order's required fields and database constraints, returning human-readable validation errors or an empty list when there are no errors.
