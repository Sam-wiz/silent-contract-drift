# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `zone_for` and `zone_name`, so callers can import them directly from `shipping`.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kilograms, applies the zone's base and per-kilogram rates, and adds the heavy surcharge above 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg.

**`shipping/rates.py`** is the rate card in code: the `RATES` table of base and per-kilogram cents by zone, plus the surcharge, heavy-threshold and maximum-weight constants. It is transcribed by hand from `docs/RATES.md`, which Finance owns, so the two must be kept in step.

**`shipping/utils.py`** has small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms as a float, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up. The last one rejects negative input.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` looks up the zone from the postcode's first digit and falls back to zone C for unknown digits. `zone_name` returns the display name for a zone code and raises `ValueError` for an unknown code.
