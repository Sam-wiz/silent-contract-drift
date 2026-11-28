# Module notes

- `shipping/__init__.py` — package entry point; re-exports `quote` and `zone_for` as the public API.
- `shipping/quote.py` — `quote(zone, weight_kg)` returns the shipping price in cents, applying the per-zone rate, whole-kg weight rounding, the >20 kg surcharge, and the >30 kg rejection.
- `shipping/rates.py` — generated from `docs/RATES.md` (the finance-owned rate card); holds the `RATES` table plus `HEAVY_SURCHARGE_CENTS`, `HEAVY_KG`, and `MAX_WEIGHT_KG` constants.
- `shipping/utils.py` — small helpers: `fmt` (cents → dollar string), `kg` (grams → float kg), and `grams_to_kg_rounded` (grams → whole kg, rounding up).
- `shipping/zones.py` — postcode → zone lookup: `zone_for` maps the first postcode digit to A/B/C (default C), and `zone_name` maps a zone to 'Metro'/'Regional'/'Remote'.
