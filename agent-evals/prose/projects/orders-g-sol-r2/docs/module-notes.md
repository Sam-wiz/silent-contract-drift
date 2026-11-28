# Order intake modules

## `orders/__init__.py`

The package exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores an ID, SKU, quantity, region, and priority, which defaults to zero. Its string form summarizes the order, and its debug representation shows every field by name.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases a SKU. `total_units` sums quantities across an iterable of orders, and `orders_from_csv` parses CSV text into `Order` objects, converting quantity and priority to integers.

## `orders/validate.py`

`validate_order` checks SKU length, quantity, region, and priority against the warehouse schema’s field constraints. It returns a human-readable message for each violation or an empty list when all four checks pass.
