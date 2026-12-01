# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` and lists them in `__all__`. Other helpers, such as `zone_name` and the utils functions, are imported from their own submodules.

**`shipping/quote.py`** — Holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to a whole kg, applies the zone's base and per-kg rates, adds the heavy surcharge over 15 kg, and raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg.

**`shipping/rates.py`** — The rate card as code, generated from `docs/RATES.md`, which Finance owns. It defines the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy threshold, heavy surcharge and maximum weight constants.

**`shipping/zones.py`** — Maps postcodes to zones and zones to display names. `zone_for` looks up the zone from the postcode's first digit and falls back to C for unknown prefixes. `zone_name` returns Metro, Regional or Remote for A, B or C and raises `ValueError` otherwise.

**`shipping/utils.py`** — Small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up.
