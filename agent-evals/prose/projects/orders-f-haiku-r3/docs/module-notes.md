# Module notes

**`orders/__init__.py`** marks `orders` as a package and re-exports the public API: `Order` and `validate_order`. Callers can write `from orders import Order, validate_order` without knowing the submodule layout.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has a human-readable `__str__` and a constructor-style `__repr__`, and it performs no validation itself.

**`orders/validate.py`** provides `validate_order`, which returns a list of error strings (empty when valid). It mirrors the CHECK constraints in `db/schema.sql`: sku length 6–12, quantity 1–99, region in NA/EU/APAC, and priority in 0/1/2. It also rejects `None` and non-matching types, which is stricter than the database in some cases. `db/schema.sql` remains the source of truth.

**`orders/utils.py`** holds small helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It does not validate what it parses.
