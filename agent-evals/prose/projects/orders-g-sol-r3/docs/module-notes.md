# Orders module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass holds an ID, SKU, quantity, region, and priority, which defaults to `0`. Its string form gives a readable summary, and its representation lists every field by name.

## `orders/utils.py`

The helpers trim and uppercase SKUs, sum quantities across an iterable of orders, and parse CSV text into `Order` objects in row order. The CSV parser converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` loads the warehouse schema into an in-memory SQLite database and tries to insert the supplied order. It returns an empty list on success or a readable error on rejection. Existing warehouse rows are outside the scope of this check. `max_quantity` reads the per-order quantity limit from the same schema.
