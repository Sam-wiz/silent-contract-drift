# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` from `quote.py` and `zone_for` from `zones.py` as the public API via `__all__`.

## `shipping/quote.py`

Implements `quote(zone, weight_kg)`, which returns a shipping price in cents. Weight is rounded up to whole kilograms, quotes over 30 kg raise `ValueError`, and weights over 20 kg add a heavy surcharge. Rates come from `rates.py`.

## `shipping/rates.py`

Rate card transcribed from `docs/RATES.md` (the source of truth owned by Finance): `RATES` maps zone A/B/C to `(base_cents, per_kg_cents)`, plus `HEAVY_SURCHARGE_CENTS` and `MAX_KG` constants.

## `shipping/zones.py`

Postcode-to-zone lookup. `zone_for` maps a postcode's first digit to zone A, B, or C (unknown prefixes default to C), and `zone_name` maps a zone to its display name: Metro, Regional, or Remote.

## `shipping/utils.py`

Small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up.
