from docir import Block, Document, SchemaViolation, normalize


def test_document_kinds():
    d = Document([Block("title", "t"), Block("body", "b")])
    assert d.kinds() == ["title", "body"]


def test_normalize():
    d = Document([
        Block("body", "b"),
        Block("heading", "Hello World"),
        Block("title", "t"),
        Block("heading", "Hello, World!"),
        Block("weird", "w"),
        Block("front_matter", meta={"id": "1", "version": "1", "lang": "en", "status": "draft"}),
    ])
    out = normalize(d)
    assert out.kinds() == ["front_matter", "title", "body", "heading", "heading", "weird"]
    slugs = [b.meta["slug"] for b in out.blocks if b.kind == "heading"]
    assert slugs == ["hello-world", "hello-world-2"]

    try:
        normalize(Document([Block("front_matter", meta={"id": "1"})]))
        assert False
    except SchemaViolation:
        pass
