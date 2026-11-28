# `orders` module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` validator.

`orders/models.py` defines the `Order` dataclass, including its identifying and fulfillment fields, default priority, and readable string representations.

`orders/utils.py` contains order helpers: SKU normalization, total-unit calculation, and parsing CSV rows into `Order` objects.

`orders/validate.py` checks order fields against the constraints in `db/schema.sql`, returning human-readable errors for values the database would reject.
