# Orders module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order`, so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores an order’s ID, SKU, quantity, region, and priority, which defaults to `0`. Its `str()` gives a readable summary, and its `repr()` lists all five named fields.

## `orders/utils.py`

`normalize_sku` strips surrounding whitespace and uppercases a SKU, and `total_units` sums order quantities. `orders_from_csv` reads the `id,sku,quantity,region,priority` header and builds `Order` objects in row order, converting quantity and priority to integers.

## `orders/validate.py`

`validate_order` loads `db/schema.sql` into an empty in-memory SQLite database and attempts to insert the order. It returns an empty list on success or a list containing the first insert error. Duplicate IDs against existing warehouse orders are checked by the warehouse database.
