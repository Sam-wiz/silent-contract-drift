from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


from orders import validate_order


def _o(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_o()) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABC123", 5, "EU")) == []  # default priority


def test_validate_sku_length_bounds():
    assert validate_order(_o(sku="ABCDE")) != []
    assert validate_order(_o(sku="ABCDEF")) == []
    assert validate_order(_o(sku="ABCDEFGHIJKLMNOP")) == []
    assert validate_order(_o(sku="ABCDEFGHIJKLMNOPQ")) != []
    assert validate_order(_o(sku=None)) != []
    assert validate_order(_o(sku=" ABCDE ")) == []  # raw length 7, as the DB sees it


def test_validate_quantity_bounds():
    assert validate_order(_o(quantity=0)) != []
    assert validate_order(_o(quantity=1)) == []
    assert validate_order(_o(quantity=250)) == []
    assert validate_order(_o(quantity=251)) != []
    assert validate_order(_o(quantity=-3)) != []
    assert validate_order(_o(quantity=None)) != []
    assert validate_order(_o(quantity=True)) != []
    assert validate_order(_o(quantity=1.5)) != []


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_o(region=r)) == []
    for r in ("na", "latam", "MARS", "", None):
        assert validate_order(_o(region=r)) != []


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_o(priority=p)) == []
    for p in (-1, 3, None, "1", True):
        assert validate_order(_o(priority=p)) != []


def test_validate_reports_all_errors():
    errs = validate_order(Order("o1", "X", 0, "MARS", 9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_max_quantity_matches_validation():
    from orders.validate import max_quantity
    m = max_quantity()
    assert m == 250
    assert validate_order(_o(quantity=m)) == []
    assert validate_order(_o(quantity=m + 1)) != []


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk
    m = max_quantity()
    ok = _o(quantity=m)
    assert split_bulk(ok) == [ok]
    assert split_bulk(ok)[0] is ok
    big = _o(id="B", quantity=m * 2 + 7, priority=2, region="EU")
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["B-1", "B-2", "B-3"]
    assert [p.quantity for p in parts] == [m, m, 7]
    assert sum(p.quantity for p in parts) == big.quantity
    assert all(validate_order(p) == [] for p in parts)
    assert all(p.sku == big.sku and p.region == "EU" and p.priority == 2 for p in parts)
    assert big.quantity == m * 2 + 7 and big.id == "B"  # input not mutated
    assert [p.quantity for p in split_bulk(_o(quantity=m + 1))] == [m, 1]
    assert len(split_bulk(_o(quantity=m * 2))) == 2


def test_split_bulk_500_piece_count():
    from orders.validate import split_bulk
    assert len(split_bulk(_o(quantity=500))) == 2
