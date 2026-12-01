# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. `zone_name` and the utilities are not re-exported and are imported from their own modules.

**`shipping/quote.py`** — Implements `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds weight up to the next whole kg, adds the per-zone base and per-kg charge, and adds the heavy surcharge for parcels over 20 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg.

**`shipping/rates.py`** — The rate card as code, generated from `docs/RATES.md`, which Finance owns. It holds the `RATES` table of base and per-kg cents for each zone, plus the heavy threshold, surcharge, and maximum weight constants. If the rate card changes, this file must be updated to match.

**`shipping/zones.py`** — Postcode and zone lookup. `zone_for(postcode)` maps the first digit of a postcode to a zone code A, B, or C, and falls back to C for unmapped prefixes. `zone_name(zone)` returns the display name for a zone: Metro, Regional, or Remote.

**`shipping/utils.py`** — Small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up. Nothing in `quote()` depends on these yet.
