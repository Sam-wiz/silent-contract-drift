# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`, and it defines `__all__` to list those two names.

**`shipping/quote.py`** — Computes shipping prices in cents. `quote(zone, weight_kg)` rounds the weight up to whole kg, adds the zone's base and per-kg charge from the rate card, adds the heavy surcharge over 15 kg, and raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. `is_heavy(weight_kg)` reports whether that weight takes the heavy surcharge, using the same rounding and validation as `quote()`. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs and returns 0 for an empty list.

**`shipping/rates.py`** — Holds the rate card as data, generated from `docs/RATES.md`, which Finance owns. It contains the `RATES` table (base and per-kg cents for zones A, B, C) and the constants for the heavy-parcel threshold, the surcharge, and the maximum accepted weight. It contains no logic, so changes to pricing should start in the rate card.

**`shipping/zones.py`** — Maps postcodes to zones and zones to display names. `zone_for(postcode)` uses the first digit of the postcode, and unknown or empty prefixes fall back to zone C. `zone_name(zone)` returns "Metro", "Regional", or "Remote" for A, B, or C and raises `ValueError` otherwise.

**`shipping/utils.py`** — Small helpers with no shipping rules. `fmt(cents)` formats cents as a dollar string, `kg(grams)` converts grams to a float number of kg without rounding, and `grams_to_kg_rounded(grams)` converts grams to whole kg rounded up, returning an int.
