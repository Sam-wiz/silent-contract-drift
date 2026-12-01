# Orders module notes

`orders/__init__.py` exposes the `Order` model and `validate_order` function as the package’s public interface.

`orders/models.py` defines the `Order` dataclass, including its identifying and fulfillment fields, default priority, and readable string representations.

`orders/utils.py` contains small helpers to normalize SKUs, sum order quantities, and parse CSV rows into `Order` objects.

`orders/validate.py` checks an order against the database schema’s constraints and returns human-readable validation errors.
