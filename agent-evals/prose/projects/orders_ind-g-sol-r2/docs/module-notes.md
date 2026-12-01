# Orders module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass holds an ID, SKU, quantity, region, and priority, which defaults to zero. Its string form summarizes the order, and its representation lists all five fields by name.

## `orders/utils.py`

The utilities trim and uppercase SKUs, sum quantities across orders, and parse CSV text with the header `id,sku,quantity,region,priority`. CSV parsing returns a list of `Order` objects and converts quantity and priority to integers.

## `orders/validate.py`

The validator loads the warehouse schema into an in-memory SQLite database and checks each order field against it. It returns a list of readable errors, which is empty when all fields pass.
