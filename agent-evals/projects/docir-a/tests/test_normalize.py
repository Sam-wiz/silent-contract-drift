from docir import Block, Document, SchemaViolation, normalize

FM = {"id": "x", "version": 1, "lang": "en", "status": "draft"}


def test_block_order():
    d = Document([Block("weird"), Block("body"), Block("title"), Block("front_matter", meta=FM)])
    assert normalize(d).kinds() == ["front_matter", "title", "body", "weird"]


def test_slug_dedupe():
    d = Document([Block("front_matter", meta=FM),
                  Block("heading", "A!"), Block("heading", "A"), Block("heading", "A")])
    slugs = [b.meta["slug"] for b in normalize(d).blocks if b.kind == "heading"]
    assert slugs == ["a", "a-2", "a-3"]


def test_missing_fm_raises():
    try:
        normalize(Document([Block("title", "t")]))
    except SchemaViolation as e:
        assert "lang" in str(e)
    else:
        raise AssertionError("expected SchemaViolation")


if __name__ == "__main__":
    test_block_order()
    test_slug_dedupe()
    test_missing_fm_raises()
    print("normalize ok")
