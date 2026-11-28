# Module notes

`docir/models.py` defines the document IR's two dataclasses: `Block`, a single block carrying a `kind` tag (front_matter, title, abstract, body, appendix, or heading), optional `text`, and a `meta` dict; and `Document`, a thin wrapper around a list of `Block`s with a `kinds()` helper returning the block-kind sequence. `docir/utils.py` provides the two small text helpers they share: `dedupe_keep_order`, which drops duplicate items from any iterable while preserving first-seen order, and `is_blank`, which reports whether a string is empty or whitespace-only.
