# Orders module notes

`orders/__init__.py` exposes the package's main public interface: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, which stores an order's ID, SKU, quantity, region, and priority, and provides readable string representations.

`orders/utils.py` contains helper functions for normalizing SKUs, totaling order quantities, and parsing order records from CSV text.

`orders/validate.py` checks order fields against the constraints in `db/schema.sql` and returns a list of validation errors.
