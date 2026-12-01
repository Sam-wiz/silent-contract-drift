# Shipping module notes

`shipping/__init__.py` exposes the package's main quote and postcode-to-zone lookup functions as its public interface.

`shipping/rates.py` contains the zone rate table and weight thresholds used to price shipping; its values follow the finance-owned rate card in `docs/RATES.md`.

`shipping/quote.py` calculates a shipping quote in cents from a zone and parcel weight, applying kilogram rounding, the heavy-parcel surcharge, and the maximum-weight rule.

`shipping/utils.py` provides helpers for formatting cents, converting grams to kilograms, and rounding gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
