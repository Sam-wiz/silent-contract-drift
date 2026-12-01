# Module notes

**`orders/__init__.py`** marks `orders` as a package and re-exports the public API: `Order` from `models` and `validate_order` from `validate`. Import from `orders` directly rather than from the submodules.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It provides a human-readable `__str__` and a constructor-style `__repr__`. It performs no validation; that is the job of `validate.py`.

**`orders/utils.py`** holds small helpers: `normalize_sku` (strip and uppercase), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser checks the header and integer fields but does not validate values.

**`orders/validate.py`** implements `validate_order`, which returns a list of error strings (empty when valid). It enforces the value rules from `db/schema.sql`: SKU length 6–16, quantity 1–250 (also exposed as `max_quantity()`), region one of NA/EU/APAC/LATAM (case-sensitive), and priority 0, 1, or 2. It also requires the types the model declares, which is stricter than SQLite in a few cases. It does not check `id`, since the schema doesn't constrain it.
