"""Helpers."""


def normalize_sku(sku):
    return sku.strip().upper()


def total_units(orders):
    return sum(o.quantity for o in orders)
