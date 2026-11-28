from ledger import Batch, Entry, Ledger, RuleViolation


def test_post_updates_balance():
    l = Ledger()
    l.post("a", 500)
    assert l.accounts["a"].balance_cents == 500


def test_account_created_on_first_post():
    l = Ledger()
    l.post("new", 10)
    assert "new" in l.accounts


def test_settle_batch_posts_entries_and_fee():
    l = Ledger()
    fee = l.settle_batch(Batch(
        entries=[Entry("ops", -1000), Entry("merchant", 1000)],
        narration="STL: test", batch_id="b1"))
    assert fee == 2  # 25bp of $10.00 gross = 2.5c, rounds down per FEE_ROUNDING
    assert l.accounts["merchant"].balance_cents == 1000
    assert l.accounts["fees"].balance_cents == -2


def test_settle_batch_rejects_bad_narration_atomically():
    l = Ledger()
    try:
        l.settle_batch(Batch(entries=[Entry("a", 100)], narration="nope"))
    except RuleViolation:
        pass
    else:
        raise AssertionError("expected RuleViolation")
    assert l.posted == []
