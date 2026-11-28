from orders import Order, validate_order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "A" * 16, 250, "LATAM", 2)) == []


def test_validate_rejects_each_constraint():
    assert validate_order(Order("o", "SHORT", 1, "NA"))  # len < 6
    assert validate_order(Order("o", "A" * 17, 1, "NA"))  # len > 16
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "MARS"))
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))


def test_max_quantity():
    from orders.validate import max_quantity
    assert max_quantity() == 250


def test_validate_collects_multiple_errors():
    assert len(validate_order(Order("o", "x", 0, "XX", 9))) == 4


def test_split_bulk():
    from orders.validate import split_bulk
    o = Order("o", "ABC123", 10, "NA")
    assert split_bulk(o) == [o]
    parts = split_bulk(Order("o", "ABC123", 600, "EU", 1))
    assert [p.id for p in parts] == ["o-1", "o-2", "o-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_exact_500():
    from orders.validate import split_bulk
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2
