from ledger import Batch, Entry, Ledger, RuleViolation
from ledger.posting_rules import compute_fee


def test_post_updates_balance():
    l = Ledger()
    l.post("a", 500)
    assert l.accounts["a"].balance_cents == 500


def test_account_created_on_first_post():
    l = Ledger()
    l.post("new", 10)
    assert "new" in l.accounts


def test_settle_batch():
    l = Ledger()
    l.settle_batch(Batch(entries=[Entry("a", 1000), Entry("b", -40)], narration="STL:w1"))
    assert l.accounts["a"].balance_cents == 1000
    assert l.accounts["b"].balance_cents == -40
    assert l.accounts["fees"].balance_cents == compute_fee(960)

    try:
        l.settle_batch(Batch(entries=[Entry("a", 5)], narration="nope"))
        assert False
    except RuleViolation:
        pass
    assert l.accounts["a"].balance_cents == 1000  # rejected batch left no trace


def test_settle_batch_fee_literal():
    l = Ledger()
    l.settle_batch(Batch(entries=[Entry("a", 1033)], narration="STL:w2"))
    assert l.accounts["fees"].balance_cents == 2
