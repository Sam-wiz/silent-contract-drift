# Orders module notes

`orders/__init__.py` exposes the package's main public interface by re-exporting `Order` and `validate_order`.

`orders/models.py` defines the `Order` dataclass, including its order fields and readable string and representation formats.

`orders/utils.py` provides SKU normalization, total-unit calculation, and CSV parsing into `Order` objects.

`orders/validate.py` checks an order against the constraints in `db/schema.sql` and returns any validation errors.
