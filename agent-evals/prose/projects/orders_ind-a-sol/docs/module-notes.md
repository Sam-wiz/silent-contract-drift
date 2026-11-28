# Order module notes

## `orders/__init__.py`

The package exports `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores the order ID, SKU, quantity, region, and priority, which defaults to zero. Its string form gives a short summary, and its debug representation shows all five field names and values.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases a SKU, and `total_units` sums order quantities. `orders_from_csv` parses rows into `Order` objects in input order and converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` loads `db/schema.sql` into an in-memory SQLite database and attempts to insert the order. It returns an empty list on success or a message for the first rejection. Each call checks a single order in an empty database.
