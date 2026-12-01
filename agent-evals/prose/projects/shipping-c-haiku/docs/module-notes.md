# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `zone_for` and `zone_name` and lists them in `__all__`, so callers can import them directly from `shipping`.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to a whole kg, applies the zone's base and per-kg rates, and adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. `quote_many(parcels)` takes a list of `(zone, weight_kg)` pairs and returns the sum of their `quote()` prices in cents, with an empty list totalling 0.

**`shipping/rates.py`** is the rate card as code. It holds the `RATES` table (base and per-kg cents for zones A, B and C) and the constants for the heavy threshold, the surcharge and the maximum weight. It was written by hand from `docs/RATES.md`, which Finance owns and which is the source of truth.

**`shipping/utils.py`** has small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg rounded up. The last one raises `ValueError` for negative input.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` looks up the zone from the postcode's first digit and falls back to zone C for unknown prefixes. `zone_name` turns a zone code into its display name (Metro, Regional or Remote) and raises `ValueError` for an unknown code.
