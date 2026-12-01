# Orders module notes

`orders/__init__.py` exposes the package's public API by re-exporting the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its identifier, SKU, quantity, region, and priority, along with readable string and representation methods.

`orders/utils.py` contains order helpers: SKU normalization, summing order quantities, and parsing order records from CSV text.

`orders/validate.py` validates an order against the constraints defined in `db/schema.sql` and returns a list of human-readable errors, or an empty list when valid.
