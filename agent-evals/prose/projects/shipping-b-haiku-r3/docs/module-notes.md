# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote`, `zone_for` and `zone_name` and lists them in `__all__`, so callers can write `from shipping import quote` without knowing the submodules.

**`shipping/quote.py`** — Implements `quote(zone, weight_kg)`, which returns the price in cents. It rounds weight up to a whole kg, applies base plus per-kg pricing, adds the heavy surcharge above 15 kg, and raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. `is_heavy` reports whether a parcel takes the surcharge, using the same rounded weight and validation as `quote`. `quote_many` sums `quote` over a batch of `(zone, weight_kg)` pairs and fails the whole batch if any parcel is invalid.

**`shipping/rates.py`** — Holds the rate card as code: the `RATES` table (a `Rate` named tuple per zone) and the constants `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. Its header says it is generated from `docs/RATES.md`, but it was written by hand, so `docs/RATES.md` (owned by Finance) is the source of truth and the two must be kept in sync by hand.

**`shipping/utils.py`** — General helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg rounding up. Nothing in `quote.py` uses these yet.

**`shipping/zones.py`** — Maps a postcode to a zone code by its first digit with `zone_for` (unknown prefixes fall back to 'C'), and maps a zone code to a display name with `zone_name` ('A' → Metro, 'B' → Regional, 'C' → Remote). The name lookup raises `ValueError` for unknown zones.
