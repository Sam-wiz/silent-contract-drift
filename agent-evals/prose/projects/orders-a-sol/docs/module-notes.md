# Order module notes

## `orders/__init__.py`

The package exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores an ID, SKU, quantity, region, and priority, which defaults to zero. Its string form summarizes the order for readers, and its representation lists all five fields by name.

## `orders/utils.py`

The helpers strip surrounding whitespace and uppercase SKUs, sum quantities across an iterable of orders, and parse CSV text into `Order` objects. The CSV parser expects the header `id,sku,quantity,region,priority` and converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` tries inserting a single order into an empty in-memory SQLite table created from [the warehouse schema](../db/schema.sql). It returns an empty list on success or human-readable errors for invalid values.
