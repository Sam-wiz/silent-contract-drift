# Orders module notes

`orders/__init__.py` exposes the package’s main public API, `Order` and `validate_order`, so callers can import them directly from `orders`.

`orders/models.py` defines the `Order` dataclass, which stores an order’s ID, SKU, quantity, region, and priority, and provides readable string and representation formats.

`orders/utils.py` contains helper functions to normalize SKUs, sum order quantities, and parse CSV text with the required header into `Order` objects.

`orders/validate.py` checks an order’s required values and field constraints against the warehouse schema, returning a list of human-readable validation errors.
