# Orders module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass holds an ID, SKU, quantity, region, and priority, which defaults to zero. Its string form summarizes the order, and its representation shows every field by name.

## `orders/utils.py`

The helpers parse CSV rows into `Order` objects, strip surrounding whitespace and uppercase SKUs, and sum quantities across an iterable of orders. CSV parsing converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` loads the warehouse schema into an empty in-memory SQLite database and attempts to insert the order. It returns an empty list on success or a list containing the first constraint or value error.
