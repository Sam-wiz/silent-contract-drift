# Module notes

**`orders/__init__.py`** marks `orders` as a package and re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. It holds no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has an explicit `__repr__` that shows every field and a `__str__` that gives a shorter, log-friendly summary. It does no validation; that lives in `validate.py`.

**`orders/utils.py`** holds small helpers: `normalize_sku` (trim and upper-case a SKU), `total_units` (sum the quantities of a set of orders), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The parser converts quantity and priority to integers, treats an empty priority as 0, and raises `ValueError` with the line number on bad input. It does not validate the values.

**`orders/validate.py`** provides `validate_order`, which returns a list of readable error strings and an empty list for a valid order. Its rules mirror `db/schema.sql`: SKU of 6 to 16 characters, quantity from 1 to 250, region exactly NA, EU, APAC or LATAM, and priority 0, 1 or 2. It also rejects booleans and non-integer numbers, which SQLite would otherwise accept. `max_quantity()` returns the schema's upper quantity limit. The tests check it against a real SQLite database built from the schema.
