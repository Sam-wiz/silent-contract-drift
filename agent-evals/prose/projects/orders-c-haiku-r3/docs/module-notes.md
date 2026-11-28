# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` from `models` and `validate_order` from `validate`, so callers can write `from orders import Order, validate_order`. It holds no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has a custom `__repr__` that shows every field in constructor form, and a `__str__` that gives a short human-readable summary. It does no validation; that lives in `validate.py`.

**`orders/utils.py`** holds small helpers. `normalize_sku` strips and uppercases a SKU, and `total_units` sums the quantities of a collection of orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects, keeping values as written and raising `ValueError` with a line number on malformed input. It does not run validation on the rows it produces.

**`orders/validate.py`** implements `validate_order`, which returns a list of error strings and an empty list for a valid order. Each rule mirrors a column constraint in `db/schema.sql`: SKU length 6–16 (counted the way SQLite counts it), quantity 1–250, region exactly `NA`, `EU`, `APAC` or `LATAM`, and priority 0, 1 or 2. `max_quantity()` returns the quantity ceiling (250) from the same constant the validator uses. It rejects wrong Python types, including booleans, and does not check `id`, whose uniqueness the schema enforces at table level.
