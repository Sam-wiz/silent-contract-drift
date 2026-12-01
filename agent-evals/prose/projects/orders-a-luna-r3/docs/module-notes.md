# Orders module notes

`orders/__init__.py` exposes the package's public interface: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its readable string and representation formats.

`orders/utils.py` provides SKU normalization, order quantity totals, and CSV parsing into `Order` objects.

`orders/validate.py` checks orders against the constraints in `db/schema.sql` and returns a list of validation errors.
