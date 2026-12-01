# Order module notes

## `orders/__init__.py`

The package initializer exposes the `Order` model and `validate_order` function so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores the order ID, SKU, quantity, region, and priority, which defaults to zero. Its string form gives a readable summary, and its representation shows all five named fields for debugging.

## `orders/validate.py`

`validate_order` loads `db/schema.sql` into an in-memory SQLite database and attempts to insert the order. It returns an empty list on success or a list containing the first error SQLite reports, with tailored messages for the schema's check constraints.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases the SKU, while `total_units` sums order quantities. `orders_from_csv` reads CSV text with the header `id,sku,quantity,region,priority` and builds orders in row order, converting quantity and priority to integers.
