# Orders module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order`, so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass holds the order ID, SKU, quantity, region, and priority, which defaults to zero. Its string form gives a readable summary, and its representation shows each field by name.

## `orders/utils.py`

`normalize_sku` strips surrounding whitespace and uppercases the SKU, and `total_units` sums order quantities. `orders_from_csv` parses rows with the header `id,sku,quantity,region,priority` into a list of orders in input order, converting quantity and priority to integers.

## `orders/validate.py`

`validate_order` checks SKU length, quantity, region, and priority against the warehouse rules. It returns a human-readable message for each invalid field or an empty list when all checks pass. `max_quantity` returns the per-row quantity limit used by the validator. See [the warehouse schema](../db/schema.sql).
