# Orders module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its identifier, SKU, quantity, region, default priority, and readable string representations.

`orders/utils.py` provides SKU normalization, total-unit aggregation, and CSV parsing into `Order` objects.

`orders/validate.py` checks an order against the constraints in `db/schema.sql` and returns human-readable validation errors.
