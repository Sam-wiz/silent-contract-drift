# Order module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` for callers to import directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores the order ID, SKU, quantity, region, and priority, which defaults to zero. Its string form summarizes the order, and its representation shows each named field for debugging.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases the SKU, while `total_units` sums quantities across an iterable of orders. `orders_from_csv` reads the required five-column CSV, skips blank rows, and creates orders in input order with integer quantities and priorities.

## `orders/validate.py`

`validate_order` applies the field constraints from `db/schema.sql` to SKU length, quantity, region, and priority. It returns a list of human-readable messages for the fields that fail validation, or an empty list when all checks pass.
