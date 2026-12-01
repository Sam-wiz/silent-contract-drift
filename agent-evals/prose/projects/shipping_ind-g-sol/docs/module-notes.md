# Shipping module notes

## `shipping/__init__.py`

The package initializer exposes `quote()` and `zone_for()` so storefront callers can import both directly from `shipping`.

## `shipping/quote.py`

`quote(zone, weight_kg)` returns a price in cents using the zone's base charge and per-kilogram rate. It rounds weight up for the per-kilogram charge, adds 500 cents when the parcel weighs more than 15 kg, and raises `ValueError` above 30 kg. `quote_many(parcels)` adds the individual quotes for a list of zone and weight pairs.

## `shipping/rates.py`

`RATES` maps each zone to its base charge and per-kilogram rate in cents. The module also defines the surcharge amount, surcharge threshold, and maximum parcel weight from [Finance's rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats cents as a dollar string, `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to kilograms and rounds up to a whole number.

## `shipping/zones.py`

`zone_for()` looks up a zone by the first character of a postcode and defaults to C for unrecognized prefixes. `zone_name()` returns Metro for A, Regional for B, and Remote for C.
