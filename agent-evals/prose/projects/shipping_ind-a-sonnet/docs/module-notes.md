# Module notes

## `shipping/__init__.py`

Defines the package's public API: it re-exports `quote` and `zone_for`, which are the two names storefront code should import from `shipping`.

## `shipping/rates.py`

Holds the rate card as constants, taken from `docs/RATES.md` (which Finance owns and which is the source of truth). `RATES` maps each zone to a `(base, per_kg)` pair in cents, and `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG` hold the surcharge rules. When the rate card changes, update this file to match it.

## `shipping/quote.py`

Provides `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, then adds the zone's base price, the per-kg price times the rounded weight, and the heavy surcharge for parcels over 20 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. All prices come from `rates.py`.

## `shipping/zones.py`

Maps postcodes to zones and zones to display names. `zone_for(postcode)` looks up the first character of the postcode in `PREFIX_ZONES` and falls back to zone C. `zone_name(zone)` returns "Metro", "Regional" or "Remote" for A, B or C, and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small helpers. `fmt(cents)` renders cents as a dollar string, `kg(grams)` converts grams to kilograms, and `grams_to_kg_rounded(grams)` converts grams to whole kg, rounding up. Nothing in `quote.py` uses these yet.
