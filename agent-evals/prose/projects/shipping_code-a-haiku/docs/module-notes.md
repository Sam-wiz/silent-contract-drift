# Module notes

**`shipping/__init__.py`** — Package entry point. Re-exports `quote` and `zone_for` so callers can import them directly from `shipping`.

**`shipping/quote.py`** — Computes shipping prices in integer cents. `quote(zone, weight_kg)` rounds the weight up to whole kg, applies the zone's base and per-kg rates from `rates.py`, adds the heavy surcharge above the rate card's heavy threshold, and rejects unknown zones, non-positive weights and parcels over 30 kg with `ValueError`.

**`shipping/rates.py`** — The rate card of record, owned by Finance. It holds the per-zone base and per-kg prices, the heavy threshold and surcharge, and the maximum accepted weight. Change prices here, and keep `quote.py` in line with it.

**`shipping/zones.py`** — Maps postcodes to shipping zones and zones to display names. `zone_for` uses the postcode's first digit and falls back to zone C; `zone_name` maps A, B and C to "Metro", "Regional" and "Remote", and raises `ValueError` for anything else.

**`shipping/utils.py`** — Small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up.
