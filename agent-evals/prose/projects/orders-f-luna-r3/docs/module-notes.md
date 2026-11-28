# Orders module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its identifying and fulfillment fields, a default priority, and readable string representations.

`orders/utils.py` contains small order helpers: SKU normalization, summing quantities, and parsing CSV rows into `Order` objects.

`orders/validate.py` checks an order's fields against the constraints in `db/schema.sql` and returns human-readable database errors for violations.
