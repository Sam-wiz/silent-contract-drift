# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `is_heavy`, `quote`, `quote_many`, `zone_for` and `zone_name` and lists them in `__all__`, so callers can write `from shipping import quote` without knowing the submodules.

**`shipping/quote.py`** — Implements `quote(zone, weight_kg)`, which returns the shipping price in integer cents. It rounds the weight up to whole kg, applies base plus per-kg pricing from `rates.py`, and adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg.

**`shipping/rates.py`** — Holds the rate card as constants: the `RATES` table of base and per-kg cents for zones A, B and C, the heavy threshold and surcharge, and the maximum accepted weight. Its values must match `docs/RATES.md`, which Finance owns; this module is the only place the code reads prices from.

**`shipping/utils.py`** — Small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg rounded up. `kg` is not used by `quote()`, and nothing in the package currently calls `grams_to_kg_rounded` either.

**`shipping/zones.py`** — Maps postcodes to zones and zone codes to names. `zone_for` uses the first digit of the postcode (1–2 → A, 3–4 → B, 5 → C) and falls back to C for anything else. `zone_name` returns Metro, Regional or Remote for A, B or C and raises `ValueError` for other codes.
