# Module notes

**`orders/__init__.py`** marks `orders` as a package and re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. It contains no logic of its own, and it is the only place that defines the package's public surface through `__all__`.

**`orders/models.py`** defines `Order`, a dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has no validation of its own; that lives in `validate.py`. It also defines a human-readable `__str__` and an explicit `__repr__` that mirrors the dataclass format.

**`orders/utils.py`** holds small helpers: `normalize_sku` trims and upper-cases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser checks the header and cell counts and converts quantity and priority to integers, but it does not validate values, so its output should go through `validate_order` before use.

**`orders/validate.py`** contains `validate_order`, which returns a list of human-readable error strings and an empty list for a valid order. Its rules mirror the CHECK constraints in `db/schema.sql`: SKU length 6–16, quantity 1–250, region exactly NA, EU, APAC or LATAM, and priority 0, 1 or 2. It also provides `max_quantity()`, which returns the quantity ceiling (250). It is deliberately stricter than SQLite in places (it rejects booleans, floats and non-string SKUs), and it does not check `id` uniqueness, which needs the table.
