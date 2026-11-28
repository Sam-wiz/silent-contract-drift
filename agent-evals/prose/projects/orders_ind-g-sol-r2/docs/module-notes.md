# Order module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores an order ID, SKU, quantity, region, and priority. Priority defaults to zero. Its string form gives a readable summary, and its representation shows all five fields as constructor arguments.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases a SKU, while `total_units` sums order quantities. `orders_from_csv` reads rows under the `id,sku,quantity,region,priority` header, converts quantity and priority to integers, and returns `Order` objects in input order.

## `orders/validate.py`

`validate_order` checks the SKU length, quantity range, allowed regions, and allowed priorities. It returns a readable error for each failed check and an empty list when all checks pass. `max_quantity` returns the per-row quantity limit enforced by the validator. [Warehouse schema](../db/schema.sql)
