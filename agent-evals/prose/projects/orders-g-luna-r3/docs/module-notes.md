# Module notes

`orders/__init__.py` exposes the package's main public interface: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, which stores an order's ID, SKU, quantity, region, and priority, and provides readable string representations.

`orders/validate.py` checks an order against the constraints in the warehouse schema and returns human-readable errors for invalid values.

`orders/utils.py` contains helper functions to normalize SKUs, total order quantities, and parse CSV text into `Order` objects.
