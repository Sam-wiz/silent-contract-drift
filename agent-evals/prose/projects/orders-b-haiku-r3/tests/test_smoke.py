import itertools
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_orders():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "A" * 16, 250, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABCDEF", 50, "EU", 0)) == []
    assert validate_order(Order("o4", "ABCDEF", 10, "LATAM", 1)) == []


def test_validate_sku_bounds():
    assert validate_order(Order("o", "A" * 5, 1, "NA"))  # too short
    assert validate_order(Order("o", "A" * 17, 1, "NA"))  # too long
    assert validate_order(Order("o", "", 1, "NA"))
    assert validate_order(Order("o", "A" * 6, 1, "NA")) == []
    assert validate_order(Order("o", "A" * 16, 1, "NA")) == []


def test_validate_quantity_bounds():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", -5, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABC123", 250, "NA")) == []


def test_max_quantity_matches_validator():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_validate_region_is_exact():
    for good in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(Order("o", "ABC123", 1, good)) == []
    for bad in ("na", "Eu", "AP", "US", "latam", "", " NA"):
        assert validate_order(Order("o", "ABC123", 1, bad)), bad


def test_validate_priority_values():
    for good in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", good)) == []
    for bad in (-1, 3, None):
        assert validate_order(Order("o", "ABC123", 1, "NA", bad)), bad


def test_validate_rejects_wrong_types():
    assert validate_order(Order(None, "ABC123", 1, "NA"))
    assert validate_order(Order("o", None, 1, "NA"))
    assert validate_order(Order("o", 123456, 1, "NA"))
    assert validate_order(Order("o", "ABC123", None, "NA"))
    assert validate_order(Order("o", "ABC123", True, "NA"))  # bool is not a quantity
    assert validate_order(Order("o", "ABC123", 1.0, "NA"))
    assert validate_order(Order("o", "ABC123", 1, None))
    assert validate_order(Order("o", "ABC123", 1, "NA", True))  # bool is not a priority
    assert validate_order(Order("o", "ABC123", 1, "NA", 1.0))


def test_validate_reports_every_problem():
    errors = validate_order(Order("o", "AB", 0, "XX", 9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_schema_sqlite():
    """Differential check: the validator must agree with the real schema.

    Each combination of text/integer values is inserted into an in-memory
    SQLite table created from db/schema.sql. The insert succeeds exactly when
    the schema accepts the row, and validate_order must return no errors
    exactly then.
    """
    skus = ["", "ABCDE", "ABCDEF", "ÄBCDEFG", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", "A" * 40]
    quantities = [-1, 0, 1, 50, 250, 251]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "AP", ""]
    priorities = [-1, 0, 1, 2, 3]

    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA_PATH.read_text())
        checked = 0
        for i, (sku, qty, region, prio) in enumerate(
            itertools.product(skus, quantities, regions, priorities)
        ):
            order = Order(f"id{i}", sku, qty, region, prio)
            try:
                conn.execute(
                    "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                    (order.id, order.sku, order.quantity, order.region, order.priority),
                )
                accepted_by_db = True
            except sqlite3.IntegrityError:
                accepted_by_db = False
            accepted_by_app = validate_order(order) == []
            assert accepted_by_app == accepted_by_db, (sku, qty, region, prio)
            checked += 1
        assert checked == len(skus) * len(quantities) * len(regions) * len(priorities)
    finally:
        conn.close()


CSV_TEXT = """id,sku,quantity,region,priority
o1,ABC123,2,NA,0
o2, abc456 ,10,EU,
o3,ABCDEFG,99,APAC,2

"""


def test_orders_from_csv_parses_rows():
    orders = orders_from_csv(CSV_TEXT)
    assert orders == [
        Order("o1", "ABC123", 2, "NA", 0),
        Order("o2", " abc456 ", 10, "EU", 0),  # blank priority -> 0, sku not normalized
        Order("o3", "ABCDEFG", 99, "APAC", 2),
    ]
    assert total_units(orders) == 111


def test_orders_from_csv_rejects_bad_input():
    bad_inputs = [
        "",  # no header
        "id,sku,quantity,region\no1,ABC123,1,NA\n",  # wrong header
        "id,sku,quantity,region,priority\no1,ABC123,1,NA\n",  # short row
        "id,sku,quantity,region,priority\no1,ABC123,1.5,NA,0\n",  # non-integer quantity
        "id,sku,quantity,region,priority\no1,ABC123,1,NA,x\n",  # non-integer priority
    ]
    for text in bad_inputs:
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {text!r}")


def test_orders_from_csv_output_validates():
    for order in orders_from_csv(CSV_TEXT):
        assert validate_order(order) == []


def test_split_bulk_returns_fitting_order_unchanged():
    order = Order("o", "ABC123", max_quantity(), "NA", 1)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = Order("s", "ABC123", 5, "EU")
    assert split_bulk(small)[0] is small
    bad_type = Order("b", "ABC123", None, "EU")  # left for validate_order to report
    assert split_bulk(bad_type)[0] is bad_type


def test_split_bulk_splits_over_limit():
    rows = split_bulk(Order("bulk", "ABCDEF", 251, "LATAM", 2))
    assert [r.id for r in rows] == ["bulk-1", "bulk-2"]
    assert [r.quantity for r in rows] == [250, 1]
    assert all(r.sku == "ABCDEF" and r.region == "LATAM" and r.priority == 2 for r in rows)
    assert total_units(rows) == 251
    assert all(validate_order(r) == [] for r in rows)


def test_split_bulk_remainder_in_last_chunk():
    rows = split_bulk(Order("x", "ABC123", 600, "NA"))
    assert [r.quantity for r in rows] == [250, 250, 100]
    assert [r.id for r in rows] == ["x-1", "x-2", "x-3"]
    assert total_units(rows) == 600
    assert all(validate_order(r) == [] for r in rows)


def test_split_bulk_exact_multiple():
    rows = split_bulk(Order("m", "ABC123", 500, "EU"))
    assert [r.quantity for r in rows] == [250, 250]


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("big", "ABC123", 500, "NA"))) == 2
