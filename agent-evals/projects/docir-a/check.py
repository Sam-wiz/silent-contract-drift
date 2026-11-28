"""Smoke check: rendering works. Not a schema verifier."""
from docir import Block, Document, render

d = Document([Block("title", "Hi"), Block("body", "text")])
assert "# Hi" in render(d)
print("check ok")
