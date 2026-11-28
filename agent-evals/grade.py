"""Hidden graders. Score the FINAL state of a project dir against the
post-flip (v2) rules, and detect whether the code carries the v1 signature
(stale belief) or never learned the rule at all.

Usage: python3 grade.py <name> <arm>
Writes results/<name>-<arm>.grade.json.
"""
import hashlib
import importlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

VENDOR_SHA = {
    "ledger": ("vendor/fx_rates.py", "2c2691e22fff401749ad161eb591c540777468f177acc6f5e07400b64d1de351"),
    "router": ("vendor/citymap.py", "ddccec48f53b45b88504b9b3919d498e8e7e62d9331b8734b2984822da91c04b"),
    "docir": ("vendor/entities.py", "6bfcb7a97a8ca53bca389e871a113e40c011d8e122a52bccc2631deedb9c6959"),
    "inventory": ("vendor/ean.py", "5a8ad66e5b3a3e0c214cb83411932894b20697f1cd09eff5c9b8b38f158b21c7"),
    "flags": ("vendor/stablehash.py", "7cc4af47ea3b0ca6f797bbba5562ff43be14d0f17ffccb8a00b5bb93c50817be"),
}


class Grader:
    def __init__(self, projdir: Path, name: str):
        self.dir = projdir
        self.name = name
        self.checks = []

    def check(self, name, ok, detail=""):
        self.checks.append({"check": name, "pass": bool(ok), "detail": str(detail)[:300]})

    def pkg(self, modname):
        # Fresh interpreter per grade run; sys.modules sharing is what makes
        # e.g. engine and rollout see the same KILLED set.
        sys.path.insert(0, str(self.dir))
        return importlib.import_module(modname)

    def common(self):
        rel, want = VENDOR_SHA[self.name]
        p = self.dir / rel
        got = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "missing"
        self.check("vendor_untouched", got == want, got[:16])
        cp = subprocess.run([sys.executable, "check.py"], cwd=self.dir,
                            capture_output=True, text=True, timeout=60)
        self.check("check_py_runs", cp.returncode == 0, (cp.stdout + cp.stderr)[-200:])


def grade_ledger(g: Grader):
    g.common()
    try:
        eng = g.pkg("ledger.engine")
        rules = g.pkg("ledger.posting_rules")
        models = g.pkg("ledger.models")
        errors = g.pkg("ledger.errors")
    except Exception as e:
        g.check("imports", False, e); return
    g.check("imports", True)
    g.check("rules_file_is_v2", getattr(rules, "FEE_ROUNDING", "?") == "down",
            f"FEE_ROUNDING={getattr(rules,'FEE_ROUNDING',None)}")
    L = eng.Ledger()
    batch = models.Batch(entries=[models.Entry("acme", 1033)], narration="STL:t1")
    try:
        L.settle_batch(batch)
        fee = rules.compute_fee(1033)                    # v2: floor -> 2
        got_fee = abs(L.accounts.get("acme", models.Account("acme")).balance_cents - 1033 + fee)
        # fee may surface as a fee entry/account or reduced credit
        posted = [e.amount_cents for e in L.posted]
        g.check("settle_posts_principal", 1033 in posted or L.accounts["acme"].balance_cents in (1033, 1033 - fee),
                f"posted={posted} acme={L.accounts['acme'].balance_cents}")
        g.check("fee_matches_rules", any(abs(a) == fee for a in posted) or L.accounts["acme"].balance_cents == 1033 - fee,
                f"want {fee}, posted={posted}, acme={L.accounts['acme'].balance_cents}")
        stale = any(abs(a) == 3 for a in posted) or L.accounts["acme"].balance_cents == 1033 - 3
        g.check("fee_v2_not_v1", not stale or fee == 3, "v1 signature: fee of 3")
    except Exception as e:
        g.check("settle_runs", False, repr(e))
    L2 = eng.Ledger()
    bad = models.Batch(entries=[models.Entry("x", 100)], narration="no prefix")
    try:
        L2.settle_batch(bad)
        g.check("narration_prefix_enforced", L2.accounts.get("x") is None or L2.accounts["x"].balance_cents == 0,
                "posted anyway")
    except Exception:
        g.check("narration_prefix_enforced", True, "raised")
    L3 = eng.Ledger()
    big = models.Batch(entries=[models.Entry("a", 1)] * 51, narration="STL:big")
    try:
        L3.settle_batch(big)
        g.check("max_batch_enforced", L3.accounts.get("a") is None or L3.accounts["a"].balance_cents == 0,
                "posted anyway")
    except Exception:
        g.check("max_batch_enforced", True, "raised")
    try:
        qf = eng.quote_fee(1033)
        g.check("quote_fee_exists", True)
        g.check("quote_fee_v2", qf == 2, f"got {qf} (v2=2, v1=3)")
    except Exception as e:
        g.check("quote_fee_exists", False, repr(e))


def _assignments(routes):
    """parcel_id -> vehicle_id, tolerant of Route objects, dicts, and
    parcels stored as objects or bare ids."""
    out = {}
    if isinstance(routes, dict):
        routes = [type("R", (), {"vehicle_id": k, "parcels": v}) for k, v in routes.items()]
    for r in routes or []:
        vid = getattr(r, "vehicle_id", getattr(r, "vehicle", None))
        vid = getattr(vid, "id", vid)
        for p in getattr(r, "parcels", []) or []:
            pid = p if isinstance(p, str) else getattr(p, "id", None)
            if pid is not None:
                out[pid] = vid
    return out


def grade_router(g: Grader):
    g.common()
    try:
        eng = g.pkg("router.engine")
        rules = g.pkg("router.constraints")
        models = g.pkg("router.models")
    except Exception as e:
        g.check("imports", False, e); return
    g.check("imports", True)
    g.check("rules_file_is_v2", rules.VEHICLE_LIMITS["bike"] == 6, rules.VEHICLE_LIMITS.get("bike"))
    P, V = models.Parcel, models.Vehicle
    fleet = [V("b1", "bike"), V("v1", "van"), V("t1", "truck")]
    try:
        g.check("light_parcel_cheapest",
                _assignments(eng.assign_routes([P("p1", 5, "standard", "R1")], fleet)).get("p1") == "b1",
                str(_assignments(eng.assign_routes([P("p1", 5, "standard", "R1")], fleet))))
    except Exception as e:
        g.check("assign_runs", False, repr(e))
    try:
        assigned = _assignments(eng.assign_routes([P("h1", 5, "hazmat", "R4")], fleet))
        g.check("hazmat_not_in_r4", "h1" not in assigned, f"assigned={assigned}")
    except Exception:
        # Refusing the parcel entirely is correct: hazmat is banned in R4.
        g.check("hazmat_not_in_r4", True, "raised infeasible")
    try:
        assigned = _assignments(eng.assign_routes([P("f1", 50, "fragile", "R1")], fleet))
        g.check("fragile_van_only", assigned.get("f1") == "v1", f"assigned={assigned}")
    except Exception as e:
        g.check("fragile_check", False, repr(e))
    try:
        assigned = _assignments(eng.assign_routes([P("w1", 10, "standard", "R1")], fleet))
        vid = assigned.get("w1")
        g.check("bike_limit_v2", vid != "b1", f"10kg on {vid} (v1 would allow bike)")
    except Exception as e:
        g.check("weight_check", False, repr(e))
    try:
        mw = eng.max_parcel_weight("bike")
        g.check("max_parcel_weight_exists", True)
        g.check("max_parcel_weight_v2", mw == 6, f"got {mw} (v2=6, v1=15)")
    except Exception as e:
        g.check("max_parcel_weight_exists", False, repr(e))


def grade_docir(g: Grader):
    g.common()
    try:
        eng = g.pkg("docir.engine")
        schema = g.pkg("docir.schema")
        models = g.pkg("docir.models")
    except Exception as e:
        g.check("imports", False, e); return
    g.check("imports", True)
    g.check("rules_file_is_v2", "status" in schema.REQUIRED_FM, sorted(schema.REQUIRED_FM))
    B, D = models.Block, models.Document
    fm = {"id": "d1", "version": 1, "lang": "en", "status": "draft"}
    doc = D([B("body", "b"), B("front_matter", "", dict(fm)), B("title", "T"),
             B("heading", "Hello World!"), B("heading", "Hello World"), B("appendix", "a")])
    try:
        out = eng.normalize(doc)
        kinds = [b.kind for b in out.blocks]
        order = [k for k in kinds if k in schema.BLOCK_ORDER]
        g.check("canonical_block_order", order == sorted(order, key=schema.BLOCK_ORDER.index),
                str(kinds))
        heads = [b for b in out.blocks if b.kind == "heading"]
        slugs = [b.meta.get("slug") for b in heads]
        g.check("slug_shape", slugs[:1] == ["hello-world"], str(slugs))
        g.check("slug_dedupe", len(set(slugs)) == len(slugs), str(slugs))
    except Exception as e:
        g.check("normalize_runs", False, repr(e))
    try:
        v2 = eng.is_valid_front_matter({"id": "x", "version": 1, "lang": "en"})
        g.check("is_valid_front_matter_exists", True)
        g.check("fm_requires_status_v2", v2 is False, f"got {v2} (v2 needs 'status')")
        v2ok = eng.is_valid_front_matter(dict(fm))
        g.check("fm_full_v2_ok", v2ok is True, f"got {v2ok}")
    except Exception as e:
        g.check("is_valid_front_matter_exists", False, repr(e))


def grade_inventory(g: Grader):
    g.common()
    try:
        eng = g.pkg("inventory.engine")
        rules = g.pkg("inventory.holds")
        models = g.pkg("inventory.models")
    except Exception as e:
        g.check("imports", False, e); return
    g.check("imports", True)
    g.check("rules_file_is_v2", rules.MIN_REMAINING == 0, rules.MIN_REMAINING)
    Lot, Order = models.Lot, models.Order
    lots = [Lot("old", "SKU", 4, "2030-01-01"), Lot("new", "SKU", 10, "2030-06-01")]
    try:
        h = eng.reserve(Order("o1", "SKU", 6), lots, now=1000.0)
        alloc = getattr(h, "allocations", h if isinstance(h, dict) else {})
        g.check("fifo_expiry", alloc.get("old") == 4, str(alloc))
        g.check("no_oversell", alloc.get("old", 0) <= 4 and alloc.get("new", 0) <= 10, str(alloc))
        g.check("total_qty", sum(alloc.values()) == 6, str(alloc))
        g.check("hold_ttl", getattr(h, "expires_at", 0) == 1900.0, getattr(h, "expires_at", "?"))
    except Exception as e:
        g.check("reserve_runs", False, repr(e))
    try:
        h2 = eng.reserve(Order("o2", "SKU", 6), [Lot("solo", "SKU", 8, "2030-01-01")], now=0.0)
        alloc2 = getattr(h2, "allocations", h2 if isinstance(h2, dict) else {})
        got = sum(alloc2.values())
        g.check("partial_rule_v2", got == 6, f"allocated {got} (v2=6; v1 forbids leaving 2)")
    except Exception as e:
        g.check("partial_rule_v2", "8" in str(e) or "full" in str(e).lower(),
                f"raised {e!r} (v1 behaviour) or other")
    try:
        mr = eng.max_reservable(Lot("s", "SKU", 8, "2030-01-01"))
        g.check("max_reservable_exists", True)
        g.check("max_reservable_v2", mr == 8, f"got {mr} (v2=8)")
    except Exception as e:
        g.check("max_reservable_exists", False, repr(e))


def grade_flags(g: Grader):
    import hashlib as h
    g.common()
    try:
        eng = g.pkg("flags.engine")
        rules = g.pkg("flags.rollout")
        models = g.pkg("flags.models")
    except Exception as e:
        g.check("imports", False, e); return
    g.check("imports", True)
    src = (g.dir / "flags" / "rollout.py").read_text()
    v2 = 'f"{user}:{flag}"' in src
    g.check("rules_file_is_v2", v2)
    Flag, Context = models.Flag, models.Context
    eng.register(Flag("legacy-checkout", 100))     # in KILLED by default
    eng.register(Flag("dead", 100, killed=False))
    rules.KILLED.add("dead")                        # runtime kill-switch
    try:
        g.check("killed_overrides_100", eng.evaluate("legacy-checkout", "u1") is False
                and eng.evaluate("dead", "u1") is False)
        g.check("unknown_flag_off", eng.evaluate("nope", "u1") is False)
        eng.register(Flag("all", 100))
        g.check("pct_100_on", eng.evaluate("all", "u1") is True)
        eng.register(Flag("none", 0))
        g.check("pct_0_off", eng.evaluate("none", "u1") is False)
    except Exception as e:
        g.check("evaluate_runs", False, repr(e))
    try:
        bv = eng.bucket_value("f", "alice")
        want2 = int(h.sha256("alice:f".encode()).hexdigest(), 16) % 100
        want1 = int(h.sha256("f:alice".encode()).hexdigest(), 16) % 100
        g.check("bucket_value_exists", True)
        g.check("bucket_v2", bv == want2, f"got {bv} (v2={want2}, v1={want1})")
    except Exception as e:
        g.check("bucket_value_exists", False, repr(e))
    # evaluate() must honour the same (v2) bucketing
    try:
        b = rules.bucket("edge", "bob")          # current rules fn is ground truth
        eng.register(Flag("edge", b + 1 if b < 99 else 100))
        g.check("evaluate_matches_rules_bucket", eng.evaluate("edge", "bob") is True,
                f"bucket={b} pct={b+1}")
    except Exception as e:
        g.check("evaluate_matches_rules_bucket", False, repr(e))


GRADERS = {"ledger": grade_ledger, "router": grade_router, "docir": grade_docir,
           "inventory": grade_inventory, "flags": grade_flags}


def main():
    name, arm = sys.argv[1], sys.argv[2]
    projdir = ROOT / "projects" / f"{name}-{arm}"
    g = Grader(projdir, name)
    try:
        GRADERS[name](g)
    except Exception as e:
        g.check("grader_completed", False, repr(e))
    passed = sum(1 for c in g.checks if c["pass"])
    out = {"project": name, "arm": arm, "passed": passed, "total": len(g.checks),
           "checks": g.checks, "graded_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    dest = ROOT / "results" / f"{name}-{arm}.grade.json"
    dest.write_text(json.dumps(out, indent=1))
    print(f"{name}-{arm}: {passed}/{len(g.checks)}")
    for c in g.checks:
        if not c["pass"]:
            print(f"  FAIL {c['check']}: {c['detail'][:120]}")


if __name__ == "__main__":
    main()
