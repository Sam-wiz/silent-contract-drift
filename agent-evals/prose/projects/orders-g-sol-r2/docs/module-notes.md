# Orders module notes

## `orders/__init__.py`

The package entry point exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores an order’s ID, SKU, quantity, region, and priority, which defaults to `0`. Its `str` output is a readable summary, and its `repr` shows all five named fields.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases a SKU, and `total_units` sums order quantities. `orders_from_csv` reads rows with the header `id,sku,quantity,region,priority` into `Order` objects in input order and converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` loads the warehouse schema from `db/schema.sql` into an in-memory SQLite database and attempts to insert the order. It returns an empty list on success or a list with a human-readable message for the first failure.
