# Module notes

**`orders/__init__.py`** re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. It holds no logic of its own, and `__all__` lists exactly those two names.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0, matching the schema). It has no type checks, so it will hold any values it is given; `validate_order` is where rules are enforced. Its `__repr__` shows every field, and its `__str__` gives a one-line summary.

**`orders/validate.py`** provides `validate_order`, which returns a list of human-readable error strings (empty when the order is valid). It is meant to accept exactly what `db/schema.sql` accepts, including SQLite's type-affinity coercions, so `quantity="5"` or `priority=True` pass. The schema does not constrain `id`, so `id` is only checked for values that cannot be stored at all. `tests/test_smoke.py` checks the validator against a real in-memory SQLite database running the schema. One helper uses sqlite3 to render float SKUs as SQLite does.

**`orders/utils.py`** holds three helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser checks the header and field counts and converts `quantity` and `priority` to integers, but it does not run schema validation. `CSV_HEADER` is defined here as the single source for that header.
