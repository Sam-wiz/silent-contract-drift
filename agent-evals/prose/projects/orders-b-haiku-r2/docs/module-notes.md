# Module notes

`orders/__init__.py` is the package entry point. It re-exports `Order` and `validate_order` and lists them in `__all__`, so callers can write `from orders import Order, validate_order`.

`orders/models.py` defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has a human-readable `__str__` and an unambiguous `__repr__`, and it does no validation of its own; that is left to `validate_order`.

`orders/validate.py` holds `validate_order(order)`, which returns a list of error strings (empty when the order is valid). Each rule mirrors one constraint in `db/schema.sql`: SKU length 6–16 (counted as SQLite does, stopping at a NUL), quantity 1–250, region exactly `NA`, `EU`, `APAC` or `LATAM`, and priority 0, 1 or 2, with NULL rejected for all four. `max_quantity()` returns the upper quantity limit (250). `split_bulk(order)` breaks an order over that limit into rows of at most 250 (ids suffixed `-1`, `-2`, …) and returns a fitting order unchanged. It is stricter than the database on types: it rejects bools, floats and numeric strings for quantity and priority, which SQLite would coerce. `id` is not checked.

`orders/utils.py` provides small helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities) and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser does not validate; it raises `ValueError` for missing columns or non-integer quantity or priority.
