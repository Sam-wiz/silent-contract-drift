# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` and lists them in `__all__`. `zone_name` and the helpers in `utils` are not re-exported; import them from their own modules.

**`shipping/quote.py`** — `quote(zone, weight_kg)` returns the price in cents. It rounds weight up to a whole kg, adds the zone's base and per-kg charge, and adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg.

**`shipping/rates.py`** — The rate card as code: a `RATES` table of (base, per-kg) cents per zone, plus the surcharge, heavy threshold and maximum weight constants. It is copied by hand from `docs/RATES.md`, which Finance owns, so the two must be kept in step by hand.

**`shipping/zones.py`** — Maps a postcode to a zone by its first digit (`zone_for`, falling back to C for unmapped digits) and maps a zone code to its name (`zone_name`: A is Metro, B is Regional, C is Remote, anything else raises `ValueError`).

**`shipping/utils.py`** — Small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms rounding up.
