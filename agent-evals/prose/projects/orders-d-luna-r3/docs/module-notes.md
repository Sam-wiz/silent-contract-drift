# Module notes

`orders/__init__.py` defines the package's public interface by exporting `Order` and `validate_order` for convenient imports.

`orders/models.py` contains the `Order` dataclass, which holds an order's ID, SKU, quantity, region, and optional priority, with readable string and representation formats.

`orders/validate.py` checks an order against the SQLite constraints in `db/schema.sql` and returns any integrity error as a human-readable string in a list.

`orders/utils.py` provides helpers to parse orders from the required CSV format, normalize SKUs, and sum quantities across orders.
