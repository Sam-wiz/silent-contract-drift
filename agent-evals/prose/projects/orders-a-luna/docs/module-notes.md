# Module notes

`orders/__init__.py` exposes the package's main `Order` model and
`validate_order` function as its public interface.

`orders/models.py` defines the `Order` dataclass with its identifying and
fulfillment fields, along with readable string and representation forms.

`orders/utils.py` contains helpers to normalize SKUs, total order quantities,
and parse CSV rows into `Order` objects.

`orders/validate.py` checks an order's SKU length, quantity, region, and
priority against the constraints in `db/schema.sql`, returning any violations.
