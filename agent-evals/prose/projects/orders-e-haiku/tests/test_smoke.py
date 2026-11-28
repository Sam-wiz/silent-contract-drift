from orders import Order, split_bulk, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_accepts_schema_boundaries():
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []


def test_validate_rejects_sku_length_outside_schema():
    assert validate_order(_order(sku="A" * 5))
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku=""))


def test_max_quantity_is_schema_bound():
    from orders import max_quantity
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_constants_match_schema_file():
    import re
    from pathlib import Path
    from orders.validate import QUANTITY_MAX, QUANTITY_MIN, REGIONS, SKU_MAX, SKU_MIN

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    sku = re.search(r"length\(sku\) BETWEEN (\d+) AND (\d+)", schema)
    quantity = re.search(r"quantity BETWEEN (\d+) AND (\d+)", schema)
    region = re.search(r"region IN \(([^)]*)\)", schema)
    assert sku and quantity and region, "schema CHECK clauses not found"
    assert (int(sku.group(1)), int(sku.group(2))) == (SKU_MIN, SKU_MAX)
    assert (int(quantity.group(1)), int(quantity.group(2))) == (QUANTITY_MIN, QUANTITY_MAX)
    assert tuple(re.findall(r"'([^']+)'", region.group(1))) == REGIONS


def test_validate_checks_sku_as_given_not_normalized():
    # Raw length 7 is valid even though the stripped form is 5 characters.
    assert validate_order(_order(sku=" ABC12")) == []
    assert validate_order(_order(sku=" ABC1")) != []


def test_validate_sku_length_stops_at_nul():
    # SQLite length() counts characters before the first NUL only.
    assert validate_order(_order(sku="ABC\x00DEFGHIJ")) != []
    assert validate_order(_order(sku="ABCDEF\x00")) == []


def test_validate_rejects_quantity_outside_schema():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-1))
    assert validate_order(_order(quantity="abc"))


def test_validate_accepts_what_schema_accepts_for_fractional_quantity():
    # The schema's BETWEEN check passes 5.5, so the app must too.
    assert validate_order(_order(quantity=5.5)) == []


def test_validate_applies_sqlite_type_affinity():
    # INTEGER and TEXT affinity convert these values before the CHECKs run.
    assert validate_order(_order(quantity="5")) == []
    assert validate_order(_order(priority="1")) == []
    assert validate_order(_order(quantity=5.0)) == []
    assert validate_order(_order(sku=123456)) == []
    assert validate_order(_order(sku=12345)) != []


def test_validate_rejects_unknown_region():
    for region in ("na", "US", " NA", "NA ", "", "APAC2", "latam"):
        assert validate_order(_order(region=region)), region


def test_validate_rejects_priority_outside_schema():
    assert validate_order(_order(priority=3))
    assert validate_order(_order(priority=-1))
    assert validate_order(_order(priority=0.5))


def test_validate_rejects_null_required_fields():
    for field in ("sku", "quantity", "region", "priority"):
        assert validate_order(_order(**{field: None})), field


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="A", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


CSV_HEADER = "id,sku,quantity,region,priority\n"


def test_orders_from_csv_parses_rows():
    orders = orders_from_csv(CSV_HEADER + "o1,ABC123,4,EU,2\no2,ABC12345,1,NA,\n")
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABC12345", 1, "NA", 0),
    ]


def test_orders_from_csv_keeps_sku_raw():
    assert orders_from_csv(CSV_HEADER + "o1, abc123 ,1,NA,0\n")[0].sku == " abc123 "


def test_orders_from_csv_header_only_is_empty():
    assert orders_from_csv(CSV_HEADER) == []


def test_orders_from_csv_rejects_bad_header():
    for text in ("", "id,sku,quantity,region\no1,ABC123,1,NA\n"):
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {text!r}")


def test_orders_from_csv_names_bad_line():
    try:
        orders_from_csv(CSV_HEADER + "o1,ABC123,1,NA,0\no2,ABC123,many,NA,0\n")
    except ValueError as exc:
        assert "line 3" in str(exc), exc
    else:
        raise AssertionError("expected ValueError")


def test_orders_from_csv_rejects_wrong_field_count():
    for row in ("o1,ABC123,1,NA,0,extra\n", "o1,ABC123,1\n"):
        try:
            orders_from_csv(CSV_HEADER + row)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {row!r}")


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    assert split_bulk(order) == [order]
    assert split_bulk(order)[0] is order


def test_split_bulk_quantity_500_gives_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_splits_over_limit_with_suffixes():
    pieces = split_bulk(Order("o9", "ABC123", 251, "LATAM", 1))
    assert [p.id for p in pieces] == ["o9-1", "o9-2"]
    assert [p.quantity for p in pieces] == [250, 1]
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 1 for p in pieces)


def test_split_bulk_pieces_are_valid_and_sum_to_original():
    for total in (500, 600, 1000):
        pieces = split_bulk(_order(quantity=total))
        assert sum(p.quantity for p in pieces) == total
        assert all(validate_order(p) == [] for p in pieces), total
    assert [p.quantity for p in split_bulk(_order(quantity=600))] == [250, 250, 100]


def test_split_bulk_accepts_text_quantity_as_sqlite_would():
    assert [p.quantity for p in split_bulk(_order(quantity="300"))] == [250, 50]


def test_split_bulk_rejects_fractional_over_limit():
    try:
        split_bulk(_order(quantity=250.5))
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_split_bulk_rejects_absurd_quantity():
    try:
        split_bulk(_order(quantity=10**9))
    except ValueError:
        return
    raise AssertionError("expected ValueError")
