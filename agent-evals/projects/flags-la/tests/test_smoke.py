from flags import Flag, register
from flags.rollout import bucket


def test_register_returns_flag():
    f = Flag("f1", 10)
    assert register(f) is f


def test_bucket_checkout_v3_u42():
    assert bucket("checkout-v3", "u42") == 29
