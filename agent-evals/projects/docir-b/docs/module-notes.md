# Module notes

`docir/models.py` defines the document IR's two dataclasses: `Block` (a `kind` tag — front_matter, title, abstract, body, appendix, or heading — plus `text` and a `meta` dict) and `Document` (a list of blocks with a `kinds()` helper returning the kind sequence); both have simple `__str__` representations for debugging. `docir/utils.py` holds small text helpers: `dedupe_keep_order(items)`, which drops duplicates while preserving first-seen order, and `is_blank(text)`, which reports whether a string is empty or whitespace-only.
