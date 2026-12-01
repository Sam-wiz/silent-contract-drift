# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `zone_for` and `zone_name` so callers can import them directly from `shipping`.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kg, applies the zone's base and per-kg rates, adds the heavy surcharge above 20 kg, and raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg.

**`shipping/rates.py`** is the rate card in code: the `RATES` table of (base, per-kg) cents per zone, plus the heavy-surcharge threshold and amount and the maximum accepted weight. It is generated from `docs/RATES.md`, which Finance owns, so changes to prices belong in that document first.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` looks up the zone from the postcode's first digit and falls back to zone C for unrecognised digits. `zone_name` turns a zone code into its display name ("Metro", "Regional" or "Remote").

**`shipping/utils.py`** has small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms as a float, and `grams_to_kg_rounded` converts grams to whole kg rounded up using integer math.
