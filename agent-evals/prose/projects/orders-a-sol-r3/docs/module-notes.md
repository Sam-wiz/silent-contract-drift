# Order intake modules

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass holds an order's ID, SKU, quantity, region, and priority, which defaults to zero. Its string form provides a readable summary, and its representation shows all five named fields.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases a SKU. `total_units` sums quantities across an iterable of orders. `orders_from_csv` reads the `id,sku,quantity,region,priority` header and converts each data row into an `Order` with integer quantity and priority.

## `orders/validate.py`

`validate_order` checks one order by attempting an insert into an in-memory SQLite database initialized from `db/schema.sql`. It returns an empty list on success or a list with a message describing the first failure SQLite reports.
