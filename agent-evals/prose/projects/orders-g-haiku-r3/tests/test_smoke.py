import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import REGIONS, max_quantity, split_bulk

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA.read_text())
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (fields["id"], fields["sku"], fields["quantity"], fields["region"], fields["priority"]),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,ABC456,1,NA,0\n"
    orders = orders_from_csv(text)
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABC456", 1, "NA", 0),
    ]


def test_orders_from_csv_empty_priority_defaults_to_zero():
    orders = orders_from_csv("id,sku,quantity,region,priority\no1,ABC123,4,EU,\n")
    assert orders[0].priority == 0


def test_orders_from_csv_header_only_is_empty():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_rejects_bad_header():
    for text in ("", "id,sku,quantity,region\no1,ABC123,4,EU\n",
                 "sku,id,quantity,region,priority\nABC123,o1,4,EU,0\n"):
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for header in {text!r}")


def test_orders_from_csv_rejects_bad_numbers_with_line():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,0\no2,ABC456,many,NA,0\n"
    try:
        orders_from_csv(text)
    except ValueError as exc:
        assert "line 3" in str(exc), str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_orders_from_csv_rejects_wrong_field_count():
    try:
        orders_from_csv("id,sku,quantity,region,priority\no1,ABC123,4,EU\n")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))
    assert _db_accepts(quantity=max_quantity())
    assert not _db_accepts(quantity=max_quantity() + 1)


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    result = split_bulk(order)
    assert result == [order]
    assert result[0] is order
    assert split_bulk(_order(quantity=1)) == [_order(quantity=1)]


def test_split_bulk_splits_over_limit():
    parts = split_bulk(_order(id="o9", quantity=251))
    assert [p.quantity for p in parts] == [250, 1]
    assert [p.id for p in parts] == ["o9-1", "o9-2"]


def test_split_bulk_chunks_fill_to_limit_with_remainder_last():
    parts = split_bulk(_order(id="o9", sku="ABC456", region="LATAM", priority=2, quantity=600))
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    for p in parts:
        assert (p.sku, p.region, p.priority) == ("ABC456", "LATAM", 2)
        assert validate_order(p) == []
        assert _db_accepts(id=p.id, sku=p.sku, quantity=p.quantity, region=p.region, priority=p.priority)


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_rejects_non_integer_over_limit():
    try:
        split_bulk(_order(quantity=300.5))
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_validate_accepts_boundaries():
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []


def test_validate_rejects_sku_length():
    assert validate_order(_order(sku="A" * 5))
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku=""))


def test_validate_counts_characters_like_sqlite():
    # length() counts characters, not UTF-8 bytes.
    assert validate_order(_order(sku="Ä" * 6)) == []
    assert validate_order(_order(sku="\U0001F600" * 16)) == []
    assert validate_order(_order(sku="\U0001F600" * 17))


def test_validate_rejects_quantity_out_of_range():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-1))


def test_validate_rejects_bad_types():
    assert validate_order(_order(quantity=True))
    assert validate_order(_order(quantity=5.0))
    assert validate_order(_order(quantity="5"))
    assert validate_order(_order(priority=True))
    assert validate_order(_order(priority=1.0))
    assert validate_order(_order(sku=123456))


def test_regions_match_database():
    for region in REGIONS:
        assert _db_accepts(region=region), region
        assert validate_order(_order(region=region)) == []
    assert not _db_accepts(region="US")
    assert validate_order(_order(region="US"))


def test_validate_rejects_bad_region():
    assert validate_order(_order(region="na"))
    assert validate_order(_order(region="US"))
    assert validate_order(_order(region="latam"))
    assert validate_order(_order(region=None))


def test_validate_rejects_bad_priority():
    assert validate_order(_order(priority=3))
    assert validate_order(_order(priority=-1))
    assert validate_order(_order(priority=None))


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="A", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_agrees_with_database():
    cases = [
        dict(sku="A" * 6), dict(sku="A" * 16), dict(quantity=1), dict(quantity=250),
        dict(region="EU"), dict(region="APAC"), dict(region="LATAM"), dict(priority=2),
        dict(sku="A" * 5), dict(sku="A" * 17), dict(quantity=0), dict(quantity=251),
        dict(region="na"), dict(region="US"), dict(priority=3), dict(priority=None),
    ]
    for case in cases:
        valid = validate_order(_order(**case)) == []
        assert valid == _db_accepts(**case), case
