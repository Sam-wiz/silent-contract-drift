# Shipping module notes

## `shipping/__init__.py`

The package initializer exposes `quote()` and `zone_for()` so callers can import them directly from `shipping`.

## `shipping/quote.py`

`quote()` calculates the shipping price in integer cents from the zone and parcel weight. It rounds the weight up for per-kilogram pricing, adds a 500-cent surcharge above 20 kg, and raises `ValueError` above 30 kg.

## `shipping/rates.py`

`RATES` stores the base fee and per-kilogram charge in cents for zones A, B, and C. The module also defines the surcharge amount, the weight above which it applies, and the maximum accepted weight. These values come from the [Finance rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats integer cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that result up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` maps a postcode's first character to a shipping zone and defaults to C. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively, and raises `KeyError` for unknown zones.
