# Orders module notes

`orders/__init__.py` exposes the package's main public interface: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its identifying and fulfillment fields and readable string representations.

`orders/utils.py` provides SKU normalization, order-unit totals, and CSV parsing into `Order` objects.

`orders/validate.py` checks an order against the database schema and returns human-readable errors for orders that cannot be inserted.
