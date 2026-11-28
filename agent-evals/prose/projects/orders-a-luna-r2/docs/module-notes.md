# Orders module notes

`orders/__init__.py` exposes the main `Order` model and `validate_order` function as the package's public API.

`orders/models.py` defines the `Order` dataclass, including its identifying and fulfillment fields, a default priority, and readable string representations.

`orders/validate.py` checks whether an order can be inserted under the warehouse database constraints and returns human-readable errors when SQLite rejects it.

`orders/utils.py` provides helpers to normalize SKUs, total quantities across orders, and parse CSV text with the required order header into `Order` objects.
