# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` from `models` and `validate_order` from `validate` through `__all__`, so callers can write `from orders import Order, validate_order`. It contains no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It adds a readable `__str__` (for example `Order o1: 4 x ABC123 (EU, priority 0)`) and an unambiguous `__repr__` that round-trips through `eval`. It performs no validation; that is the job of `validate.py`.

**`orders/validate.py`** provides `validate_order(order)`, which returns a list of human-readable error strings and an empty list when the order is valid. Its rules mirror the CHECK and NOT NULL constraints in `db/schema.sql`: SKU length 6 to 16 (counted the way SQLite's `length()` counts, up to the first NUL), quantity 1 to 250 (exposed as `max_quantity()`), region one of `NA`, `EU`, `APAC` or `LATAM` (case-sensitive), and priority 0, 1 or 2. Non-integer quantities and priorities are rejected even though SQLite would coerce some of them. The `id` field is not checked.

**`orders/utils.py`** holds small helpers. `normalize_sku` strips and uppercases a SKU, `total_units` sums quantities across an iterable of orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser raises `ValueError` with a line number for a bad header or a non-integer quantity or priority, and it does not run validation.
