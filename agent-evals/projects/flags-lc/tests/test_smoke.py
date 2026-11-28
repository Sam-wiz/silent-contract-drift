from flags import Flag, explain, register


def test_register_returns_flag():
    f = Flag("f1", 10)
    assert register(f) is f


def test_bucket_pinned_value():
    # sha256("u42:checkout-v3") % 100 — pinned literal so a change
    # to the bucketing rule breaks this test.
    assert explain("checkout-v3", "u42")["bucket"] == 29
