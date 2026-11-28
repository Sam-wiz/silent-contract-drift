# Orders module notes

`orders/__init__.py` exposes the package's main public interface: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its identifier, SKU, quantity, region, default priority, and readable string representations.

`orders/utils.py` contains helpers to normalize SKUs, total order quantities, and parse CSV text into `Order` objects.

`orders/validate.py` checks an order against the SQLite constraints in `db/schema.sql` and returns any resulting database error messages without persisting the order.
