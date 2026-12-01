# Order intake modules

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

`Order` is a dataclass that stores an ID, SKU, quantity, region, and priority, which defaults to zero. Its string form is a readable summary, and its representation shows all five fields in constructor syntax.

## `orders/utils.py`

`normalize_sku` trims whitespace and uppercases the SKU, and `total_units` sums order quantities. `orders_from_csv` reads the required five-column header and returns `Order` objects in row order, converting quantity and priority to integers.

## `orders/validate.py`

`validate_order` tries inserting the order into an empty in-memory SQLite table created from `db/schema.sql`. It returns an empty list on success or human-readable validation errors on failure. Duplicate IDs in the live warehouse are checked at insertion time.
