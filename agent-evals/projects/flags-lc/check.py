"""Smoke check: the registry works. Not a rules verifier."""
from flags import Flag, register

register(Flag("x", 50))
print("check ok")
