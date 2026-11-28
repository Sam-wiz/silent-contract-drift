from docir import Block, Document, SchemaViolation, normalize


def test_document_kinds():
    d = Document([Block("title", "t"), Block("body", "b")])
    assert d.kinds() == ["title", "body"]


def test_normalize():
    fm = Block("front_matter", meta={"id": "1", "version": "1", "lang": "en", "status": "draft"})
    d = Document([Block("body", "b"), fm, Block("title", "T"),
                  Block("heading", "A"), Block("heading", "A"), Block("x", "?")])
    out = normalize(d)
    assert out.kinds() == ["front_matter", "title", "body", "heading", "heading", "x"]
    assert [b.meta["slug"] for b in out.blocks if b.kind == "heading"] == ["a", "a-2"]
    try:
        normalize(Document([Block("title", "t")]))
        assert False
    except SchemaViolation:
        pass
