# Orders module notes

`orders.__init__` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders.models` defines the `Order` dataclass, including its identifying and fulfillment fields, a default priority, and readable string representations.

`orders.utils` provides SKU normalization, total-unit aggregation, and CSV parsing that builds `Order` objects from rows with the required header.

`orders.validate` checks an order's SKU length, quantity, region, and priority against the constraints represented by the warehouse schema, returning human-readable errors.
