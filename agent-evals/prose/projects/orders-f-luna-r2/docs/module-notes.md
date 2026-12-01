# Orders module notes

`orders.__init__` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders.models` defines the `Order` dataclass, including its order fields and readable string and debug representations.

`orders.validate` checks an order against the constraints declared in `db/schema.sql` and returns a list of validation error messages.

`orders.utils` provides SKU normalization, total-unit calculation, and CSV parsing into `Order` objects.
