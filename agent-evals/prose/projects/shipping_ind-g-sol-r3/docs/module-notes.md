# Shipping module notes

## `shipping/__init__.py`

Exposes `quote()` and `zone_for()` at the package level so callers can import both directly from `shipping`.

## `shipping/quote.py`

Calculates a shipping quote in integer cents by adding the zone's base charge to its per-kilogram rate multiplied by the weight rounded up to a whole kilogram. It adds 500 cents for parcels over 15 kg and raises `ValueError` for parcels over 30 kg. `quote_many()` sums individual quotes for a list of parcels.

## `shipping/rates.py`

Stores each zone's base and per-kilogram charges in cents, along with the heavy surcharge threshold, surcharge amount, and parcel weight limit. The [finance rate card](RATES.md) is the source of truth.

## `shipping/utils.py`

Provides helpers to format cents as a dollar string, convert grams to kilograms, and convert grams to whole kilograms rounded up.

## `shipping/zones.py`

Maps the first character of a postcode to a zone, defaulting to C for unrecognized prefixes. It also maps A, B, and C to Metro, Regional, and Remote, respectively.
