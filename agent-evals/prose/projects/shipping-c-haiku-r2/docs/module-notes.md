# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` and lists them in `__all__`. `zone_name`, `RATES`, and the helpers in `utils` are not re-exported, so callers import them from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to a whole kg, applies the zone's base and per-kg rate, and adds the heavy surcharge above 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg.

**`shipping/rates.py`** is the rate card as data: the `RATES` table of (base, per-kg) cents per zone, plus the surcharge amount, the surcharge threshold, and the maximum weight. It is meant to mirror `docs/RATES.md`, which Finance owns, so changes to prices start there.

**`shipping/zones.py`** maps postcodes to zones. `zone_for(postcode)` looks up the first digit and falls back to zone C for unrecognised prefixes. `zone_name(zone)` turns a zone code into a display name: Metro for A, Regional for B, and Remote for C.

**`shipping/utils.py`** contains small helpers. `fmt(cents)` formats cents as a dollar string, `kg(grams)` converts grams to kilograms without rounding, and `grams_to_kg_rounded(grams)` converts grams to whole kilograms, rounding up. The last one rejects negative input.
