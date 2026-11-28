# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. It declares them in `__all__` and holds no logic of its own.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns a shipping price in cents. It rounds the weight up to whole kg, applies the base and per-kg rates for the zone, and adds the heavy surcharge above 15 kg. It raises `ValueError` for an unknown zone, a non-positive or non-finite weight, or a parcel over 30 kg. All prices come from `rates.py`. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs and returns 0 for an empty list.

**`shipping/rates.py`** is the rate card of record, and Finance owns it. It holds the per-zone base and per-kg prices in cents, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Code that quotes shipping must reproduce it exactly, so changes to prices belong here and not in the logic.

**`shipping/utils.py`** holds small formatting and unit helpers. `fmt(cents)` renders cents as a dollar string, `kg(grams)` converts grams to a float number of kilograms, and `grams_to_kg_rounded(grams)` converts grams to whole kilograms rounded up.

**`shipping/zones.py`** maps postcodes to shipping zones. `zone_for(postcode)` uses the first digit of the postcode and falls back to zone C for unknown prefixes. `zone_name(zone)` returns the display name for a zone ("Metro", "Regional" or "Remote") and raises `ValueError` for any other zone.
