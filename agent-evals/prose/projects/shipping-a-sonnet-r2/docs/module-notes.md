# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` as the public API (`__all__`), so callers can write `from shipping import quote, zone_for`. Other helpers, such as `zone_name` and the functions in `utils`, are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. Weight is rounded up to a whole kg, and the price is base + per-kg × rounded weight. Parcels over 20 kg (judged on the actual weight, not the rounded one) add the heavy surcharge. It raises `ValueError` for an unknown zone, a weight of zero or less, or a parcel over 30 kg. All prices and limits come from `rates.py`.

## `shipping/rates.py`

The rate table and limits, transcribed from `docs/RATES.md`, which is the source of truth and is owned by Finance. `RATES` maps each zone to a (base cents, per-kg cents) pair. `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG` hold the surcharge rules and the weight limit. It is maintained by hand, so any change to the rate card needs a matching edit here.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for(postcode)` maps the first digit of a postcode to zone A, B or C, and anything unrecognised falls back to C. `zone_name(zone)` turns a zone letter into its display name (Metro, Regional or Remote) and raises `ValueError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the rest of the package. `fmt` formats cents as a dollar string, `kg` converts grams to kg exactly, and `grams_to_kg_rounded` converts grams to whole kg, rounded up. Nothing in `quote.py` calls these yet.
