# Shipping module notes

## `shipping/__init__.py`

The package initializer exposes `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `shipping/quote.py`

`quote()` returns the shipping price in cents for a zone and parcel weight. It rounds the weight up for the per-kilogram charge, applies the heavy surcharge above its threshold, and raises `ValueError` above the weight limit.

## `shipping/rates.py`

This module contains the base price and per-kilogram price for each zone, plus the surcharge threshold, surcharge amount, and maximum parcel weight. Finance maintains the source values in the [rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` uses the first character of a postcode to look up a zone and defaults to C for unmapped prefixes. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively.
