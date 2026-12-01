# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` as the public API. Other helpers, such as `zone_name` and the functions in `utils`, are imported from their own modules.

## `shipping/rates.py`

The rate card as Python constants, taken from `docs/RATES.md`, which is the source of truth and is owned by Finance. `RATES` maps each zone to a `(base cents, per-kg cents)` tuple. `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE_CENTS` and `MAX_WEIGHT_KG` hold the 15 kg surcharge threshold, the 500-cent surcharge and the 30 kg acceptance limit. Update this file whenever the rate card changes.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents, and `quote_many(parcels)`, which sums `quote` over `(zone, weight_kg)` pairs. The price is base plus per-kg times the weight rounded up to a whole kg. The heavy surcharge is added when the actual weight is over 15 kg. Parcels over 30 kg raise `ValueError`, as do unknown zones and non-positive weights. The limit and surcharge checks use the unrounded weight.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for` maps a postcode's first character to zone A, B or C through `PREFIX_ZONES`, and anything unmapped falls back to C. `zone_name` turns a zone letter into a display name (Metro, Regional or Remote) and raises `ValueError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the rest of the package. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts whole grams to whole kg, rounding up with integer math.
