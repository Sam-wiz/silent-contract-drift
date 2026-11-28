# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote`, `zone_for` and `zone_name` so callers can `from shipping import ...`.

## `shipping/rates.py`

The rate card transcribed from `docs/RATES.md` (Finance owns the doc). Holds `RATES` — a zone → (base cents, per-kg cents) table — plus `MAX_KG` (30), `HEAVY_KG` (20) and `HEAVY_SURCHARGE` (500). Edit by hand when the card changes.

## `shipping/quote.py`

`quote(zone, weight_kg)` returns the shipping price in cents. Weight is rounded up to whole kg, priced as base + per-kg × kg, plus the 500¢ surcharge over 20 kg. Parcels over 30 kg raise `ValueError`.

## `shipping/zones.py`

Postcode → zone lookup. `zone_for` maps the first postcode digit via `PREFIX_ZONES` (unknown prefixes default to "C"); `zone_name` maps a zone letter to its display name via `ZONE_NAMES`.

## `shipping/utils.py`

Small helpers: `fmt` renders cents as a dollar string, `kg` converts grams to kilograms, and `grams_to_kg_rounded` does the same rounding up to whole kg that pricing uses.
