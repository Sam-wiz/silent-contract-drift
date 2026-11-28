"""Shipping quotes."""
from .quote import quote, quote_many
from .zones import zone_for, zone_name

__all__ = ["quote", "quote_many", "zone_for", "zone_name"]
