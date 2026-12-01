# Module notes

**`orders/__init__.py`** marks `orders` as a package and re-exports the public API: `Order` from `models` and `validate_order` from `validate`. Callers can write `from orders import Order, validate_order` without knowing the submodule layout.

**`orders/models.py`** defines `Order`, a dataclass with fields `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It adds an explicit `__repr__` that shows every field and a `__str__` that gives a short readable summary. It holds no validation; that lives in `validate.py`.

**`orders/validate.py`** provides `validate_order(order)`, which returns a list of human-readable error strings and an empty list for a valid order. It mirrors the constraints in `db/schema.sql` (as of 2026-09): SKU length 6 to 16, quantity 1 to 250, region in NA/EU/APAC/LATAM, priority in 0/1/2, and NOT NULL on the required fields. `max_quantity()` returns the upper quantity bound, and `split_bulk(order)` splits an over-limit order into parts the database accepts (ids suffixed `-1`, `-2`, …) and returns an in-limit order unchanged. It rejects values that SQLite would silently coerce, such as a float quantity or a bool priority. `id` is not checked because the schema puts no constraint on it.

**`orders/utils.py`** holds small helpers. `normalize_sku` strips and upper-cases a SKU, `total_units` sums the quantities of a collection of orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser parses without validating, so callers should run `validate_order` on its output.
