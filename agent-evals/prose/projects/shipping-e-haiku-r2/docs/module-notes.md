# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for`, so callers can write `from shipping import quote, zone_for` without knowing the submodules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns a shipping price in cents. It rounds the weight up to whole kg, prices it as base plus per-kg cost for the zone, adds the heavy surcharge over 15 kg, and `quote_many` totals a list of `(zone, weight_kg)` pairs by calling `quote` on each, and rejects unknown zones, non-positive weights and anything over 30 kg with `ValueError`.

**`shipping/rates.py`** is the rate card in code: the `RATES` table of base and per-kg cents by zone, plus the surcharge, threshold and weight-limit constants. It is transcribed from `docs/RATES.md`, which Finance owns, so the two must be kept in step by hand.

**`shipping/utils.py`** has small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg rounding up.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` looks at the first digit of a postcode and falls back to zone C for unrecognised input. `zone_name` gives the display name for a zone code: Metro for A, Regional for B, Remote for C.
