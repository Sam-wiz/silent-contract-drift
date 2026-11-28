# Orders module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass holds the ID, SKU, quantity, region, and priority for one warehouse order. Priority defaults to zero. The model provides a readable summary with `str()` and a field-by-field representation with `repr()`.

## `orders/utils.py`

The helpers strip surrounding whitespace and uppercase SKUs, sum quantities across an iterable of orders, and parse CSV text into a list of `Order` objects. The CSV parser expects the header `id,sku,quantity,region,priority` and converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` checks SKU length, quantity, region, and priority against the order constraints defined in [the database schema](../db/schema.sql). It returns a list of readable errors, which is empty when all checks pass.
