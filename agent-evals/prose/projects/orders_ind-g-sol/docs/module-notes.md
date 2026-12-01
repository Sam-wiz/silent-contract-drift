# Order intake modules

## `orders/__init__.py`

The package entry point exports the `Order` dataclass and the `validate_order` function so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores an order's ID, SKU, quantity, region, and priority, which defaults to 0. Its string form summarizes the order, and its representation displays all five named fields.

## `orders/utils.py`

`normalize_sku` strips surrounding whitespace and uppercases a SKU, while `total_units` sums quantities across orders. `orders_from_csv` reads rows with the header `id,sku,quantity,region,priority` into `Order` objects and converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` checks one order against `db/schema.sql` using an in-memory SQLite database. It returns an empty list when the insert succeeds or a list of human-readable field errors when validation fails.
