# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` from `quote.py` and `zone_for` from `zones.py` so callers can do `from shipping import quote, zone_for` without knowing the internal layout.

## `shipping/rates.py`

The rate table, generated from `docs/RATES.md` (the finance-owned rate card of record). Holds `RATES` mapping each zone to its `(base cents, per-kg cents)` pair, plus the `HEAVY_THRESHOLD_KG`/`HEAVY_SURCHARGE` constants for the over-15 kg surcharge and `MAX_WEIGHT_KG` for the 30 kg acceptance limit.

## `shipping/quote.py`

Pricing logic. `quote(zone, weight_kg)` looks up the zone's base and per-kg rates, rounds weight up to whole kg, adds the heavy surcharge above 15 kg, and raises `ValueError` for parcels over 30 kg. `quote_many(parcels)` sums `quote` over a list of `(zone, weight_kg)` pairs. Both return cents.

## `shipping/zones.py`

Postcode geography. `zone_for(postcode)` maps the first digit of a postcode to a zone (1–2 → A, 3–4 → B, 5 → C, anything else defaults to C), and `zone_name(zone)` gives the display name: A Metro, B Regional, C Remote.

## `shipping/utils.py`

Small shared helpers: `fmt(cents)` renders a cent amount as `$12.34`-style text, `kg(grams)` converts grams to kilograms, and `grams_to_kg_rounded(grams)` does the same but rounds up to the next whole kg, matching the rate card's rounding rule.
