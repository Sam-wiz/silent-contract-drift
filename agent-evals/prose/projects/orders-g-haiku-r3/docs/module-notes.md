# Module notes

**`orders/__init__.py`** marks `orders` as a package and re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. It holds no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with fields `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It adds a readable `__str__` and a constructor-style `__repr__`. It does no validation; that lives in `validate.py`.

**`orders/validate.py`** provides `validate_order(order)`, which returns a list of error strings and an empty list for a valid order. Its rules mirror the constraints in `db/schema.sql`: SKU of 6–16 characters, integer quantity 1–250, region exactly `NA`, `EU`, `APAC`, or `LATAM`, and priority 0, 1, or 2. It also provides `max_quantity()`, which returns the quantity upper bound (250), and `split_bulk(order)`, which splits an order over that bound into orders with ids suffixed `-1`, `-2`, … (an order that fits is returned unchanged). It rejects values the database would coerce, such as floats, numeric strings, and booleans, and it does not check `id`.

**`orders/utils.py`** holds small helpers: `normalize_sku` (trim and uppercase), `total_units` (sum of quantities across orders), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser raises `ValueError` with the line number on a bad header, a wrong field count, or an unparseable number, and it does not run validation.
