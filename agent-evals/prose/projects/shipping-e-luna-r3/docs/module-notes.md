# Shipping module notes

`shipping/__init__.py` exposes the package's main quote and postcode-to-zone lookup functions as its public interface.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying the rate card's rounding, surcharge, and weight limit.

`shipping/rates.py` stores the zone base and per-kilogram rates, heavy-parcel surcharge, surcharge threshold, and maximum accepted weight from the finance-owned rate card.

`shipping/utils.py` provides helpers to format cents as dollars and convert weights from grams to kilograms, including rounding up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
