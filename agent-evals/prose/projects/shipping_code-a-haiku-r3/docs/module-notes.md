# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for`, so callers can write `from shipping import quote, zone_for` without knowing the submodule layout.

**`shipping/quote.py`** — Computes shipping prices in cents with `quote(zone, weight_kg)`. It rounds the weight up to whole kg, adds the zone's base plus per-kg charge, and adds the heavy surcharge above the threshold in `rates.py` (15 kg after Finance's 2026-09 revision). It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg. All prices come from `rates.py` at call time.

**`shipping/rates.py`** — The rate card of record, owned by Finance. It holds the per-zone base and per-kg prices, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Code that quotes shipping must match it exactly, so changes belong here, not in `quote.py`.

**`shipping/zones.py`** — Maps postcodes to zone codes with `zone_for`, which keys on the first digit and falls back to zone "C". It also turns a zone code into its display name with `zone_name`: Metro, Regional or Remote.

**`shipping/utils.py`** — Small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up.
