# Shipping modules

## `shipping/__init__.py`

The package initializer exposes `quote()` and `zone_for()`, so callers can import both functions directly from `shipping`.

## `shipping/quote.py`

`quote(zone, weight_kg)` returns a shipping price in cents. It rounds the weight up to a whole kilogram for the per-kilogram charge, adds the zone's base charge, and uses the original weight to determine whether the surcharge applies or the parcel exceeds the weight limit.

## `shipping/rates.py`

`RATES` maps each zone to its base charge and per-kilogram charge in cents. The module also holds the heavy-parcel threshold, surcharge amount, and maximum parcel weight from the [Finance rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats integer cents as a dollar amount. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole number of kilograms.

## `shipping/zones.py`

`zone_for()` looks up a zone from the first character of a postcode and defaults to C for unrecognized prefixes. `zone_name()` returns the display name for a zone code (Metro for A, Regional for B, and Remote for C).
