# Module notes

**`shipping/__init__.py`** exposes the package's public API: `quote` and `zone_for`. Callers import from `shipping` rather than from the submodules.

**`shipping/rates.py`** holds the rate card as data. `RATES` maps each zone to its base and per-kg price in cents, and the constants `HEAVY_SURCHARGE_KG`, `HEAVY_SURCHARGE_CENTS` and `MAX_WEIGHT_KG` hold the surcharge threshold, surcharge amount and weight limit. It mirrors `docs/RATES.md`, which Finance owns and which is the source of truth.

**`shipping/quote.py`** implements `quote(zone, weight_kg)`, which returns the price in cents. It rounds the weight up to whole kg, applies base plus per-kg pricing, adds the heavy surcharge over the threshold, and raises `ValueError` for an unknown zone, a non-positive weight or a parcel over the limit.

**`shipping/zones.py`** maps postcodes to zones with `zone_for`, which uses the first digit and falls back to zone C. It also provides `zone_name`, which turns a zone code into its display name: Metro, Regional or Remote.

**`shipping/utils.py`** contains small formatting and conversion helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms, and `grams_to_kg_rounded` converts grams to whole kg, rounding up.
