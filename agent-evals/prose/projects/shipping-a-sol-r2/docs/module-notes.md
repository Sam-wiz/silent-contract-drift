# Shipping module notes

## `shipping/__init__.py`

The package exposes `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `shipping/quote.py`

`quote(zone, weight_kg)` returns the shipping charge in integer cents. It rounds the weight up to a whole kilogram for the per-kilogram charge, adds the zone's base charge and any applicable heavy surcharge, and raises `ValueError` for parcels over 30 kg. `quote_many()` totals those charges across a list of parcels.

## `shipping/rates.py`

`RATES` stores the base and per-kilogram charges in cents for zones A, B, and C. The module also defines the 500-cent surcharge, its 15 kg threshold, and the 30 kg weight limit from the [finance rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats integer cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` looks up a postcode's first character and defaults to zone C when the prefix has no match. `zone_name()` returns Metro, Regional, or Remote for zones A, B, and C respectively.
