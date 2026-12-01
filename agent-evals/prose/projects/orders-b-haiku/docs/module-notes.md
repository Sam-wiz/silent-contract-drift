# Module notes

`orders/__init__.py` is the package entry point. It re-exports `Order` and `validate_order` and lists them in `__all__`, so callers can write `from orders import Order, validate_order` without knowing the submodule layout.

`orders/models.py` defines `Order`, a dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has an explicit `__repr__`, which shows every field, and a `__str__` that gives a short readable summary. It contains no validation; that lives in `validate.py`.

`orders/validate.py` implements `validate_order(order)`, which returns a list of human-readable error strings and an empty list for a valid order. Each rule mirrors one column constraint in `db/schema.sql`: SKU length 6–16, quantity 1–250, region in NA/EU/APAC/LATAM, and priority in 0/1/2. `max_quantity()` returns the upper quantity limit. It is stricter than SQLite in two places: SKU must be a string, and quantity and priority must be ints, not bools or floats. The `id` column is not checked, because its only constraint is uniqueness across rows.

`orders/utils.py` holds small helpers. `normalize_sku` strips and upper-cases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser converts numbers and reports malformed lines with their line number, but it does not run validation, so callers should pass its output through `validate_order`.
