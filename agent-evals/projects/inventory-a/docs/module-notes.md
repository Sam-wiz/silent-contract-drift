# Module notes

`inventory/models.py` defines the domain dataclasses for the reservation flow: `Lot` (a stock lot with `id`, `sku`, `on_hand`, and ISO `expiry` date), `Order` (`id`, `sku`, requested `qty`), and `Hold` (`order_id`, a per-lot `allocations` dict, and an `expires_at` timestamp); each has a `__str__` for readable logging. `inventory/utils.py` holds two generic helpers: `clamp(value, lo, hi)` bounds a value to a range, and `partition(items, pred)` splits an iterable into matching and non-matching lists.
