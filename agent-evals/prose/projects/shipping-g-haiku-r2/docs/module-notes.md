# Module notes

**`shipping/__init__.py`** — The package's public surface. It re-exports `quote`, `quote_many`, `zone_for` and `zone_name`, so callers can write `from shipping import quote` without knowing the submodules.

**`shipping/quote.py`** — `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kilograms, applies the zone's base and per-kg rate, and adds the heavy surcharge over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs and returns 0 for an empty list. `is_heavy(weight_kg)` reports whether a parcel takes the heavy surcharge, using the same weight checks as `quote()`.

**`shipping/rates.py`** — The rate card as constants, generated from `docs/RATES.md`. It holds the per-zone base and per-kg prices in the `RATES` table, plus the heavy-parcel threshold, surcharge and maximum weight. Finance owns the values, so change them only when the rate card changes.

**`shipping/zones.py`** — Postcode and zone lookups. `zone_for` maps a postcode's first digit to zone A, B or C, falling back to C for unrecognised prefixes. `zone_name` turns a zone code into its display name: Metro, Regional or Remote.

**`shipping/utils.py`** — Small formatting and unit helpers. `fmt` renders cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up. `grams_to_kg_rounded` is not yet used by `quote()`.
