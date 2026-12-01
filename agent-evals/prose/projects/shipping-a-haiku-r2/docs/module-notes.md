# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote`, `zone_for` and `zone_name`, so callers can write `from shipping import quote` without knowing the submodule layout.

**`shipping/quote.py`** — Computes the shipping price in cents with `quote(zone, weight_kg)`. It rounds the weight up to whole kg, adds the zone's base and per-kg charge from `rates.py`, and adds the heavy surcharge over 20 kg. It raises `ValueError` for unknown zones, non-positive weights, and parcels over 30 kg.

**`shipping/rates.py`** — The rate card as code, generated from `docs/RATES.md`, which Finance owns. It holds the per-zone `RATES` table (base and per-kg charges in cents) and the constants for the heavy-surcharge threshold and amount and the maximum accepted weight. Change prices here only after the rate card changes.

**`shipping/utils.py`** — Small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up.

**`shipping/zones.py`** — Maps postcodes to zones. `zone_for` looks up the zone from a postcode's first digit and falls back to zone C for unknown digits. `zone_name` turns a zone code into its display name (A → Metro, B → Regional, C → Remote) and raises `ValueError` for unknown codes.
