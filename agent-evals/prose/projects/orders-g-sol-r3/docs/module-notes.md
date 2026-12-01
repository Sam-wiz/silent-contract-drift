# Orders module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` so callers can import them directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores the ID, SKU, quantity, region, and priority, which defaults to zero. Its string form provides a readable summary, and its representation lists all five fields in constructor form.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases a SKU, and `total_units` sums order quantities. `orders_from_csv` reads rows with the header `id,sku,quantity,region,priority` and returns `Order` objects in row order, converting quantity and priority to integers.

## `orders/validate.py`

`validate_order` loads the [warehouse schema](../db/schema.sql) into a fresh in-memory SQLite database and attempts to insert the order. It returns an empty list on success or a human-readable message for the first validation error.
