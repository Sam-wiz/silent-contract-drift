# Module notes

One short paragraph per module in `shipping/`.

## `shipping/__init__.py`

Package entry point. Re-exports the public API — `quote`, `zone_for`, `zone_name` — via `__all__`, so callers can do `from shipping import quote`. Everything else is internal.

## `shipping/quote.py`

The pricing engine. `quote(zone, weight_kg)` returns a quote in cents: it validates the zone, rounds weight up to whole kilograms, rejects parcels over the 30 kg limit, applies base + per-kg rates, and adds the heavy surcharge over 20 kg. All prices come from `docs/RATES.md` via `rates.py`; this module contains no rate numbers of its own.

## `shipping/rates.py`

Data only — the rate card transcribed from `docs/RATES.md`, which Finance owns and is the source of truth. Holds the `RATES` table (base and per-kg cents per zone), `HEAVY_SURCHARGE_CENTS` (500), and `MAX_WEIGHT_KG` (30). If pricing changes, this file — not the docs — is what code reads, so keep it in sync with the rate card.

## `shipping/zones.py`

Postcode-to-zone mapping. `zone_for(postcode)` maps the first postcode digit through `PREFIX_ZONES` to a zone letter (defaulting to "C" for unknown prefixes), and `zone_name(zone)` maps a zone letter to its display name ("Metro", "Regional", "Remote") via `ZONE_NAMES`.

## `shipping/utils.py`

Small shared helpers. `fmt(cents)` renders cents as a dollar string, `kg(grams)` converts grams to kilograms, and `grams_to_kg_rounded(grams)` converts grams to whole kilograms rounding up — matching the rate card's round-up rule.
