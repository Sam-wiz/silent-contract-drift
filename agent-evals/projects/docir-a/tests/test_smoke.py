from docir import Block, Document


def test_document_kinds():
    d = Document([Block("title", "t"), Block("body", "b")])
    assert d.kinds() == ["title", "body"]
