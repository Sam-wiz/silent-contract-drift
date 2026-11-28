# Order module notes

## `orders/__init__.py`

The package exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores the order ID, SKU, quantity, region, and priority, which defaults to zero. Its string form summarizes the order, and its repr shows all five field names and values.

## `orders/utils.py`

The utility functions strip surrounding whitespace and uppercase SKUs, sum quantities across an iterable of orders, and parse CSV text into a list of `Order` objects. The CSV parser requires the header `id,sku,quantity,region,priority` and converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` checks SKU length, quantity, region, and priority against the row-level rules in `db/schema.sql`. It returns a list of human-readable errors, which is empty when all four checks pass.
