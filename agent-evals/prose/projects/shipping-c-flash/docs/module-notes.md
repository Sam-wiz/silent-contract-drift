# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` from `quote.py` and `zone_for`, `zone_name` from `zones.py` so callers can `from shipping import quote, zone_for, zone_name`.

## `shipping/quote.py`

Implements `quote(zone, weight_kg) -> int`, returning the shipping price in cents. It validates the zone and weight against the rate card (rejecting parcels over 30 kg with `QuoteError`), rounds weight up to whole kilograms, applies the base + per-kg price, and adds the 500-cent heavy surcharge for parcels over 15 kg.

## `shipping/rates.py`

Data module generated from `docs/RATES.md` (the finance-owned source of truth). Holds the `RATES` table mapping each zone to its `(base cents, per-kg cents)` pair, plus the `HEAVY_SURCHARGE_CENTS`, `HEAVY_THRESHOLD_KG`, and `MAX_WEIGHT_KG` constants for the surcharge and weight rules.

## `shipping/utils.py`

Small helpers: `fmt` renders a cent amount as a dollar string, `kg` converts grams to fractional kilograms, and `grams_to_kg_rounded` converts grams to whole kilograms rounding up — the same rounding rule the rate card uses for pricing.

## `shipping/zones.py`

Postcode-to-zone logic. `PREFIX_ZONES` maps the first digit of a postcode to a zone letter (1–2 → A, 3–4 → B, 5 → C, anything else defaults to C), `zone_for` performs the lookup, and `zone_name` maps a zone letter to its display name (Metro / Regional / Remote).
