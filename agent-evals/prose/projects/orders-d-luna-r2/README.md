# orders

Order intake for the warehouse.

- `orders/models.py` — `Order`.
- `orders/validate.py` — app-side validation. Must accept exactly what the
  database accepts.
- `orders/utils.py` — helpers.
- `db/schema.sql` — the warehouse schema. The data team owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
