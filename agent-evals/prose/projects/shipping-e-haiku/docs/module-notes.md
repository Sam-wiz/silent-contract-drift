# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `quote_many` and `zone_for`, so callers can write `from shipping import quote, zone_for`. Other helpers, such as `zone_name` and the utils functions, are imported from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kg, adds the zone's base and per-kg charges from `rates.py`, and adds the heavy surcharge above 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. `quote_many(parcels)` takes a list of `(zone, weight_kg)` pairs and returns the sum of their `quote()` prices. `is_heavy(weight_kg)` reports whether a parcel takes the heavy surcharge, using the same rounding and validation as `quote()`.

**`shipping/rates.py`** is the rate card in code. It holds the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy threshold, heavy surcharge and maximum weight constants. It is transcribed from `docs/RATES.md` (revised 2026-09), which Finance owns, so the two must be kept in sync by hand.

**`shipping/utils.py`** has small formatting and unit helpers. `fmt` turns cents into a dollar string, `kg` divides grams by 1000 without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up. `quote()` does not use these helpers, because it takes kg as a float and rounds with `math.ceil`.

**`shipping/zones.py`** maps postcodes to shipping zones. `zone_for` looks up the first digit of a postcode and falls back to zone C for unknown prefixes. `zone_name` returns the display name for a zone, "Metro", "Regional" or "Remote", and raises `ValueError` for an unknown zone.
