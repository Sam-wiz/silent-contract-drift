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
    fee_entry = l.settle_batch(Batch(
        entries=[Entry("a", 1000), Entry("b", -1000)],
        narration="STL:req-1",
        batch_id="b1",
    ))
    assert l.accounts["a"].balance_cents == 1000
    assert l.accounts["b"].balance_cents == -1000
    assert fee_entry.amount_cents == 2  # 25bp of 1000 gross = 2.5, rounds per FEE_ROUNDING
    assert l.accounts["fees"].balance_cents == 2


def test_settle_batch_is_atomic_on_rule_violation():
    l = Ledger()
    try:
        l.settle_batch(Batch(entries=[Entry("a", 100)], narration="no-prefix"))
    except RuleViolation:
        pass
    else:
        raise AssertionError("expected RuleViolation")
    assert "a" not in l.accounts
    assert l.posted == []
