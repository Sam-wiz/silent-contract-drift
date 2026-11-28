# Module notes

`shipping/__init__.py` is the package facade: it re-exports `quote` from `quote.py` and `zone_for`/`zone_name` from `zones.py` via `__all__`, so callers can `from shipping import quote, zone_for, zone_name`.

`shipping/quote.py` implements `quote(zone, weight_kg) -> int`, the public pricing entry point. It validates the zone against `rates.RATES` and rejects parcels over `MAX_WEIGHT_KG` (30 kg) with `ValueError`, then prices as base + per-kg × ceil(weight), adding `HEAVY_SURCHARGE_CENTS` when actual weight exceeds 20 kg. All amounts are integer cents.

`shipping/rates.py` is the rate card of record, mirroring `docs/RATES.md` (owned by Finance): the `RATES` table maps each zone to (base cents, per-kg cents), alongside `HEAVY_SURCHARGE_CENTS = 500` and `MAX_WEIGHT_KG = 30`. Any rate change must be made here and kept in sync with the doc.

`shipping/zones.py` handles postcode→zone mapping. `zone_for(postcode)` looks up the first digit in `PREFIX_ZONES` (1–2→A, 3–4→B, 5→C) and defaults to "C" for anything else; `zone_name(zone)` maps a zone letter to its display name via `ZONE_NAMES` (A→Metro, B→Regional, C→Remote) and raises `KeyError` on unknown zones.

`shipping/utils.py` holds small shared helpers: `fmt(cents)` renders cents as a dollar string, `kg(grams)` converts grams to kilograms, and `grams_to_kg_rounded(grams)` converts grams to whole kilograms rounded up — the same ceil pricing `quote` applies, but expressed for gram inputs.
