# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for`, which are the two names in `__all__`. Other helpers, such as `zone_name` and `grams_to_kg_rounded`, are imported from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to a whole kg, adds the zone's base and per-kg charge from `RATES`, and adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs, pricing each parcel on its own.

**`shipping/rates.py`** is the rate card in code: the `RATES` table of base and per-kg cents for zones A, B and C, plus the surcharge amount and the weight threshold and limit. The values are transcribed from `docs/RATES.md`, which Finance owns. The file header says to regenerate it from that document, but no generator exists in the repo yet, so changes must be made by hand.

**`shipping/zones.py`** maps postcodes to zones with `zone_for`, which looks at the first digit and falls back to zone C for unrecognised prefixes. `zone_name` turns a zone code into its display name (Metro, Regional or Remote) and raises `ValueError` for any other code.

**`shipping/utils.py`** has three small helpers. `fmt` formats cents as a dollar string, `kg` divides grams by 1000 without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up, and rejects negative input.
