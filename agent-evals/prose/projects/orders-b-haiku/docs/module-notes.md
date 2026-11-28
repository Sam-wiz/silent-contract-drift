# Module notes: `orders/`

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order` and sets `__all__` to those two names, so callers can write `from orders import Order, validate_order`. It contains no logic of its own.

**`orders/models.py`** defines `Order`, a plain dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It adds a readable `__str__` (for example, `Order o1: 4 x ABC123 to EU (priority 0)`) and an unambiguous `__repr__` that shows every field. It does no validation, so it will hold whatever values it is given.

**`orders/validate.py`** holds `validate_order(order)`, the app-side check that must accept exactly what `db/schema.sql` accepts. Each rule mirrors one column constraint: SKU length 6–16 (counted the way SQLite counts, stopping at a NUL byte), quantity 1–250, region in NA/EU/APAC/LATAM (case-sensitive), priority in 0/1/2, and NOT NULL on each column except `id`. `max_quantity()` returns the quantity ceiling (250) from the same constant the validator uses. It returns a list of readable error strings, empty when the order is valid. It deliberately rejects values of the wrong type, such as floats or numeric strings, even where SQLite would coerce them. The duplicate-id check stays in the database.

**`orders/utils.py`** contains three helpers. `orders_from_csv(text)` parses CSV with the header `id,sku,quantity,region,priority` into `Order` objects. It keeps text values as written, treats an empty priority cell as 0, and raises `ValueError` with a line number for a missing column or a non-integer quantity or priority. `normalize_sku(sku)` strips whitespace and uppercases a SKU, without checking it. `total_units(orders)` sums `quantity` across an iterable of orders.
