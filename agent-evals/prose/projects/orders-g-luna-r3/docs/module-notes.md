# Orders module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its identifiers, SKU, quantity, region, optional priority, and readable string representations.

`orders/validate.py` checks an order against the SQLite schema in `db/schema.sql` and returns database constraint errors as a list of strings.

`orders/utils.py` provides SKU normalization, total-unit aggregation, and parsing of CSV order records into `Order` objects.
