# Module notes

**`shipping/__init__.py`** marks `shipping` as a package and re-exports the public API: `quote` from `shipping.quote` and `zone_for` from `shipping.zones`. Callers can import those two names directly from `shipping`. Other helpers, such as `zone_name` and the utils functions, must be imported from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns a shipping price in cents. It rounds the weight up to a whole kilogram, adds the zone's base and per-kg rate, and adds the heavy surcharge when the parcel is over 15 kg. It raises `ValueError` for unknown zones, non-positive weights, and parcels over 30 kg. `is_heavy(weight_kg)` returns True when a parcel is strictly over 15 kg by raw weight, which is when `quote()` adds the surcharge. `quote_many(parcels)` takes an iterable of `(zone, weight_kg)` pairs and returns their total in cents by calling `quote()` on each, so it raises the same errors. All prices come from `shipping/rates.py`, which mirrors `docs/RATES.md` (revision 2026-09).

**`shipping/rates.py`** is the rate card in code. It has the `RATES` table (base and per-kg cents for zones A, B, and C) and the constants for the heavy threshold, the heavy surcharge, and the maximum accepted weight. Its header says it was generated from `docs/RATES.md`, which Finance owns, so changes should start in that document.

**`shipping/utils.py`** has small formatting and unit helpers. `fmt` turns cents into a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up. The rounding helper raises `ValueError` for negative input. Nothing in `quote()` calls it yet, because `quote()` takes kilograms directly.

**`shipping/zones.py`** maps postcodes to zones and zones to display names. `zone_for` uses the first character of a postcode and falls back to zone C for anything it doesn't recognise. `zone_name` returns Metro, Regional, or Remote for zones A, B, and C, and raises `ValueError` for anything else. The zone names are not in `docs/RATES.md`.
