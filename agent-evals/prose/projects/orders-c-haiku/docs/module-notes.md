# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` from `models` and `validate_order` from `validate`, so callers can write `from orders import Order, validate_order`. Its `__all__` lists exactly those two names.

**`orders/models.py`** defines `Order`, a dataclass with fields `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It has no validation of its own; it holds whatever it is given. It defines `__str__` for a readable summary and an explicit `__repr__` in constructor form.

**`orders/utils.py`** holds small helpers: `normalize_sku` (strips whitespace and uppercases), `total_units` (sums the quantities of a set of orders), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser does not range-check values, and it raises `ValueError` with a line number for a bad header, a wrong field count, or a non-integer quantity or priority.

**`orders/validate.py`** implements `validate_order(order)`, which returns a list of readable error strings and an empty list for a valid order. It must accept exactly what `db/schema.sql` accepts. SQLite's type affinity coerces some values before the CHECK constraints run, so the module mirrors that coercion: for example, quantity `'5'` and `5.0` are accepted, and so is quantity `5.5`. The tests in `tests/test_smoke.py` compare its decisions with an in-memory SQLite database built from the schema.
