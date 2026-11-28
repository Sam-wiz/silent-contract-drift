# Shipping module notes

`shipping/__init__.py` exposes the package's main quote function and postcode-to-zone lookup as its public interface.

`shipping/rates.py` holds the zone rate table and the surcharge threshold, surcharge amount, and maximum accepted weight transcribed from the rate card.

`shipping/quote.py` calculates a shipping price in cents from a zone and weight, rounding weight up and applying the heavy-parcel surcharge or rejecting weights above the limit.

`shipping/utils.py` provides helpers to format cents as currency and convert grams to kilograms, including rounding up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and zone codes to their display names.
