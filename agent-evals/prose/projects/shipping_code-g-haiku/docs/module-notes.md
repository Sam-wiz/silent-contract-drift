# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` through `__all__`, so callers can import them directly from `shipping`. `zone_name` and the utility helpers are not re-exported and are imported from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns a shipping price in cents. It rounds the weight up to whole kg, adds the zone base and the per-kg rate, and adds the heavy surcharge when the rounded weight is over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs and fails if any parcel is invalid. `is_heavy(weight_kg)` reports whether a parcel takes the heavy surcharge, using the same rounding and validation as `quote()`.

**`shipping/rates.py`** is the rate card of record and is owned by Finance. It holds the per-zone base and per-kg prices in cents, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Code that quotes shipping must reproduce these values exactly, so changes should come from Finance rather than from this module's callers.

**`shipping/utils.py`** contains small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg rounded up. The last one raises `ValueError` for negative input.

**`shipping/zones.py`** maps postcodes to zones and zones to display names. `zone_for` uses the first digit of the postcode and falls back to zone C for anything unrecognised. `zone_name` maps A, B and C to "Metro", "Regional" and "Remote", and raises `ValueError` for any other zone.
