# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` and `zone_for` so callers can use
`from shipping import quote` without touching the submodules.

## `shipping/rates.py`

The rate table, generated from `docs/RATES.md` (the source of truth owned by
Finance). Holds `RATES` (zone → base cents + per-kg cents) and the constants
`HEAVY_SURCHARGE`, `HEAVY_THRESHOLD_KG`, and `MAX_WEIGHT_KG`. Pure data — no
logic lives here.

## `shipping/quote.py`

The pricing engine. `quote(zone, weight_kg)` returns a price in cents: it
rejects parcels over `MAX_WEIGHT_KG` with `ValueError`, bills `base +
per_kg * ceil(weight)`, and adds `HEAVY_SURCHARGE` for parcels over the heavy
threshold. All numbers come from `rates.py`.

## `shipping/zones.py`

Postcode geography. `zone_for(postcode)` maps the postcode's first digit to a
zone via `PREFIX_ZONES`, defaulting to "C" for anything unmapped, and
`zone_name(zone)` returns the human-readable name (Metro / Regional / Remote).

## `shipping/utils.py`

Small shared helpers: `fmt` renders cents as a dollar string, `kg` converts
grams to kilograms, and `grams_to_kg_rounded` does the same but rounds up to
the next whole kg (matching the rate card's rounding rule).
