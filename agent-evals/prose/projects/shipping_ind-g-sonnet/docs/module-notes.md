# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` as the public API. `zone_name`, the helpers in `utils` and the constants in `rates` are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, prices it as base + per-kg × rounded weight, and adds the heavy surcharge when the actual weight is over 15 kg. It raises `ValueError` for an unknown zone, a weight of zero or less, or a parcel over 30 kg. `quote_many(parcels)` sums `quote` over `(zone, weight_kg)` pairs. All numbers come from `rates.py`.

## `shipping/rates.py`

The rate table and limits, written from `docs/RATES.md`, which is the source of truth and is owned by Finance. `RATES` maps each zone to a (base, per-kg) pair in cents. The module also defines `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. When the rate card changes, update this file to match it. A test checks the table against the card's current values.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for(postcode)` picks a zone letter from the postcode's first character: 1–2 give A, 3–4 give B, and anything else gives C, including 5, an empty string and unrecognised prefixes. `zone_name(zone)` turns a zone letter into "Metro", "Regional" or "Remote" and raises `ValueError` for an unknown letter.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt(cents)` formats cents as a dollar string, `kg(grams)` converts grams to kg exactly, and `grams_to_kg_rounded(grams)` converts grams to whole kg, rounded up.
