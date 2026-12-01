# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` from `quote.py` and `zone_for` from `zones.py`, and lists them in `__all__`. Callers should import from `shipping` rather than from the submodules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to a whole kg, adds the zone's base and per-kg charge from `RATES`, and adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. `quote_many(parcels)` takes a sequence of `(zone, weight_kg)` pairs and returns the total in cents, pricing each parcel with `quote()`.

**`shipping/rates.py`** is the rate card as code. It holds the `RATES` table of base and per-kg prices in cents for zones A, B and C, plus the heavy-parcel threshold and surcharge and the maximum accepted weight. It is generated from `docs/RATES.md`, which Finance owns and which is the source of truth. It was last synced to the 2026-09 revision (zone C at 1100 base and 175 per kg, heavy threshold 15 kg). If the rate card changes, update this file to match.

**`shipping/zones.py`** maps postcodes to zones. `zone_for(postcode)` uses the first digit of the postcode and falls back to zone C for unmatched prefixes. `zone_name(zone)` returns the display name for a zone: Metro, Regional or Remote.

**`shipping/utils.py`** has small helpers. `fmt(cents)` formats an amount as a dollar string, `kg(grams)` converts grams to kilograms without rounding, and `grams_to_kg_rounded(grams)` converts grams to whole kilograms, rounding up.
