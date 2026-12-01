# Orders module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, which stores an order's ID, SKU, quantity, region, and optional priority, along with readable string representations.

`orders/utils.py` contains helpers for normalizing SKUs, totaling order quantities, and parsing CSV rows into `Order` objects.

`orders/validate.py` checks order fields against the constraints in `db/schema.sql` and returns human-readable validation errors.
