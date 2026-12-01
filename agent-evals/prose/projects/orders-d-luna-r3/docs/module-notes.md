# Orders module notes

`orders/__init__.py` exposes the main public API by importing `Order` and `validate_order` and listing them in `__all__`.

`orders/models.py` defines the `Order` dataclass, including its identifying and fulfillment fields, a default priority, and readable string representations.

`orders/utils.py` provides SKU normalization, quantity totaling, and CSV parsing that converts rows with the expected header into `Order` objects.

`orders/validate.py` checks an order against the database schema using SQLite, returning an empty list for accepted rows or a human-readable error for rejected values.
