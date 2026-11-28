from flags import Flag, register


def test_register_returns_flag():
    f = Flag("f1", 10)
    assert register(f) is f
