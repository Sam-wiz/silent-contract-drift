# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `quote_many`, `zone_for` and `zone_name` so callers can import them directly from `shipping`.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the price in cents. It rounds the weight up to whole kg, applies the zone's base and per-kg rates, adds the heavy surcharge above 15 kg, and rejects parcels over 30 kg or with an unknown zone or non-positive weight. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs and fails as a whole if any parcel is invalid.

**`shipping/rates.py`** is the rate card transcribed from `docs/RATES.md`, which Finance owns and is the source of truth. It holds the per-zone base and per-kg rates in cents, plus the heavy-parcel threshold (15 kg), surcharge and maximum weight. It was last synced to the rate card revised 2026-09 (zone C at 1100 base and 175 per kg). Change it only when `docs/RATES.md` changes.

**`shipping/utils.py`** has small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg rounded up.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` uses the first digit of a postcode and falls back to zone C for anything unmapped, and `zone_name` returns the display name for a zone code (Metro, Regional or Remote).
