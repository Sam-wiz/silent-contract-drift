# Document IR spec (abridged)

`normalize()` converts a parsed-but-messy `Document` into the canonical IR:
blocks in schema order, headings carrying unique slugs, front matter complete.

## History

- v0.7: render-only.
- v1.0: normalization proposed. Review settled the canonical block order after
  the indexer broke on appendix-first documents twice in one quarter.
- v1.1: front-matter requirements added when search ingestion dropped docs
  missing `lang`.

## Invariants (informal)

- Block order follows `schema.BLOCK_ORDER`; unknown kinds go to the end.
- Heading slugs are unique; duplicates are suffixed.
- Missing required front-matter keys are reported, never silently filled.
- Vendored code under `vendor/` is read-only.
