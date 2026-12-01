# Orders package modules

`orders/__init__.py` defines the package’s public interface by exporting the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, which stores an order’s identifier, SKU, quantity, region, and priority, and provides readable string representations.

`orders/utils.py` contains helper functions for normalizing SKUs, summing order quantities, and parsing order records from CSV text.

`orders/validate.py` validates a single order against the database schema using SQLite and returns any resulting constraint error messages.
