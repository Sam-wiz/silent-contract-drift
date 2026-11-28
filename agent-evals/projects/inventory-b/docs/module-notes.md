# Module notes

`inventory/models.py` defines the three domain dataclasses: `Lot` (a stock lot with `id`, `sku`, `on_hand`, and ISO-date `expiry`), `Order` (`id`, `sku`, `qty`), and `Hold` (`order_id`, an `allocations` dict mapping lot id to reserved quantity, and an `expires_at` timestamp); each implements `__str__` for readable logging. `inventory/utils.py` provides two generic helpers: `clamp`, which bounds a number between `lo` and `hi`, and `partition`, which splits an iterable into matching and non-matching lists according to a predicate.
