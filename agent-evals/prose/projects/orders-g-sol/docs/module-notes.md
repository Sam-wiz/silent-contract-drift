# Order module notes

## `orders/__init__.py`

The package initializer exposes `Order` and `validate_order` as the public package API, so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass holds an ID, SKU, quantity, region, and priority. Priority defaults to zero. Its string form summarizes the order, and its developer representation includes all five named fields.

## `orders/utils.py`

`normalize_sku` trims surrounding whitespace and uppercases the SKU, while `total_units` sums quantities across an iterable of orders. `orders_from_csv` parses the required five-column header and its rows into `Order` objects, converts quantity and priority to integers, and raises `ValueError` for malformed input.

## `orders/validate.py`

`validate_order` loads `db/schema.sql` into a fresh in-memory SQLite database and attempts to insert the supplied order. It returns an empty list on success or a list containing the first rejection reason. `max_quantity` reads the upper bound for a single order row from the schema's quantity constraint.
