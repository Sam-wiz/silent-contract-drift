# Module notes

`shipping/quote.py` — the public pricing entry point. `quote(zone, weight_kg)`
validates the zone and weight, rounds weight up to whole kilograms, rejects
parcels over 30 kg, and returns the price in cents, including the heavy
surcharge for parcels over 15 kg. All rates come from `shipping/rates.py`,
which mirrors the rate card in `docs/RATES.md`.

`shipping/rates.py` — the rate table generated from `docs/RATES.md` (Finance
owns the card; this file must be kept in sync by hand). Holds `RATES`
(zone → base and per-kg cents) plus the `HEAVY_KG`, `HEAVY_SURCHARGE_CENTS`,
and `MAX_KG` constants.

`shipping/zones.py` — postcode and zone helpers. `zone_for(postcode)` maps a
postcode's first digit to a zone ("A"/"B"/"C", defaulting to "C"), and
`zone_name(zone)` returns the display name ("Metro"/"Regional"/"Remote").

`shipping/utils.py` — small helpers: `fmt` renders cents as a dollar string,
`kg` converts grams to kilograms, and `grams_to_kg_rounded` does the same
rounding up to whole kilograms, matching the rate card's rounding rule.

`shipping/__init__.py` — package exports; currently exposes `quote` and
`zone_for` via `__all__`.
