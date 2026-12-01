# Orders module notes

`orders/__init__.py` exposes the package's main public interface: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its identifying and fulfillment fields, a default priority, and readable string representations.

`orders/utils.py` provides SKU normalization, order quantity totals, and CSV parsing that turns rows with the expected header into `Order` objects.

`orders/validate.py` checks order fields against the constraints in `db/schema.sql` and returns human-readable validation errors.
