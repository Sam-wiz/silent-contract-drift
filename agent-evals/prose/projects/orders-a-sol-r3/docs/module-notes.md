# Order intake modules

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` for callers to import directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores the ID, SKU, quantity, region, and priority, which defaults to zero. Its string form gives a readable order summary, and its representation shows every field by name.

## `orders/validate.py`

`validate_order` loads the warehouse schema into an empty in-memory SQLite database and attempts to insert the order. It returns an empty list on success or a list containing the first insertion error.

## `orders/utils.py`

The helpers strip surrounding whitespace and uppercase SKUs, sum quantities across an iterable of orders, and parse CSV rows into `Order` objects with integer quantities and priorities.
