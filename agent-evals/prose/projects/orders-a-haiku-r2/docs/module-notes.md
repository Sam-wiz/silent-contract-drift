# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. It contains no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It adds a readable `__str__` and an unambiguous `__repr__`. The dataclass does no type or range checking; that is left to `validate_order`.

**`orders/validate.py`** provides `validate_order(order)`, which returns a list of error strings and an empty list for a valid order. It must accept exactly what `db/schema.sql` accepts, including SQLite's type coercion (for example `'5'` as a quantity). Float SKUs are measured by asking SQLite to render them, since SQLite's float formatting can't be reproduced reliably in Python. The tests compare it against a real in-memory SQLite database built from the schema.

**`orders/utils.py`** holds small helpers. `normalize_sku` strips and uppercases a SKU, `total_units` sums quantities, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser checks the header and integer values but leaves business rules to `validate_order`.
