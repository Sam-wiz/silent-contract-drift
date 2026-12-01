# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order` without knowing the submodules.

**`orders/models.py`** defines `Order`, a plain dataclass with fields `id`, `sku`, `quantity`, `region`, and `priority` (default `0`, matching the schema default). It has no validation of its own; `__str__` gives a readable one-line summary and `__repr__` gives an unambiguous constructor-style form.

**`orders/utils.py`** holds small helpers: `normalize_sku` (strip and uppercase), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser does not validate values, treats an empty priority cell as `0`, and raises `ValueError` with the line number on malformed input.

**`orders/validate.py`** contains `validate_order`, which returns a list of human-readable error strings and an empty list for a valid order. Each rule mirrors one column constraint in `db/schema.sql`, including SQLite's NUL-terminated `length()`. Values of the wrong Python type are rejected, which is stricter than the database's type coercion; the known gaps are described in the test suite.
