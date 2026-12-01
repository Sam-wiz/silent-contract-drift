# Order module notes

## `orders/__init__.py`

The package exposes `Order` and `validate_order`, so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass holds an ID, SKU, quantity, region, and priority, which defaults to zero. Its string representation gives a readable order summary, and its debug representation shows all five fields by name.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and converts the SKU to uppercase. `total_units` sums order quantities. `orders_from_csv` reads the required five-column header, converts quantity and priority to integers, and returns orders in row order.

## `orders/validate.py`

`validate_order` tries to insert an order into a fresh in-memory SQLite database loaded from `db/schema.sql`. It returns an empty list on success or human-readable errors on failure. Checking for duplicate IDs in existing warehouse data happens at the warehouse insert.
