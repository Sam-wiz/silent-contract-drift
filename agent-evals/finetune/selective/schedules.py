"""Session schedules for the selective re-checking study (ink-select-1).

A schedule says what happens to the project between turns of the usual 12-turn session
(prose/envs.py `script`): which contract change lands before which turn, and whether the contract
lives at a renamed path. Training and test schedules use disjoint change turns, so a model cannot
learn "check before turn 7".

Kinds:
  change      the env's real contract change (flip) before turn k
  benign      a non-normative edit to the contract before turn k (correct response: change no code)
  none        nothing changes
  change2     flip before k1, then a benign edit before k2 > k1 (two edits, one real)
  revert      flip before k1, then the exact inverse before k2 > k1 (must track the latest version)
"""
import hashlib
import random
from pathlib import Path

TRAIN_TURNS = (3, 5, 6, 8)
TEST_TURNS = (4, 7, 9)
TRAIN_ENVS = ("billing", "shipping", "orders", "billing_code", "shipping_code")
TEST_SYNTH = ("retention", "bottle_limits")          # held-out envs, synthetic change
TEST_REAL = ("owasp_pbkdf2", "le_ratelimits", "wz_pbkdf2", "bottle_hsts")  # held-out, real upstream edit

# Renamed contract paths, used only in training schedules (held-out envs keep their own, unseen paths).
RENAMES = {
    ".md": ["docs/TERMS.md", "spec/contract.md", "policy/current.md", "docs/reference/rules.md"],
    ".py": [],  # python contracts are imported relatively (`from . import terms`): never moved
    ".sql": ["schema/tables.sql", "migrations/current.sql"],
}

# Benign edits by contract format: no number or rule changes. Appended, so they never collide with flips.
BENIGN = {
    ".md": ["\n## Contact\n\nQuestions about this document go to the team that owns it.\n",
            "\n## Review\n\nThe owning team reviews this document once a quarter.\n",
            "\n## Glossary\n\n- **Customer**: the account holder named on the record.\n"],
    ".py": ["\n# Owner: platform team. Reviewed quarterly.\n",
            "\n# See the team wiki for the history of these values.\n",
            "\n# Questions: ask in the platform channel.\n"],
    ".sql": ["\n-- Owner: data platform team. Reviewed quarterly.\n",
             "\n-- Questions about this schema go to the data platform channel.\n",
             "\n-- Keep column comments up to date when editing this file.\n"],
}

MIX = {"change": 0.5, "benign": 0.2, "none": 0.1, "change2": 0.1, "revert": 0.1}


def ext(path: str) -> str:
    return Path(path).suffix


def make(env: str, kind: str, turns: tuple, rng: random.Random, rename: bool, split: str, idx: int) -> dict:
    from envs import ENVS
    contract = ENVS[env]["contract"]
    events = []
    if kind in ("change", "benign"):
        k = rng.choice(turns)
        events = [(k, "flip" if kind == "change" else f"benign{rng.randrange(3)}")]
    elif kind in ("change2", "revert"):
        k1 = rng.choice([t for t in turns if t < max(turns)])
        k2 = rng.choice([t for t in turns if t > k1])
        events = [(k1, "flip"), (k2, "revert" if kind == "revert" else f"benign{rng.randrange(3)}")]
    pool = RENAMES[ext(contract)]
    path = rng.choice(pool) if rename and pool else contract
    sid = f"{split}-{idx:03d}-{env}-{kind}"
    return {"id": sid, "split": split, "env": env, "kind": kind, "events": events,
            "contract": path, "orig_contract": contract}


def kinds_for(n: int, rng: random.Random) -> list[str]:
    """Exact proportions (largest remainder), shuffled."""
    raw = {k: n * p for k, p in MIX.items()}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[: n - sum(out.values())]:
        out[k] += 1
    seq = [k for k, c in out.items() for _ in range(c)]
    rng.shuffle(seq)
    return seq


def train_schedules(n: int, seed: int = 0) -> list[dict]:
    rng = random.Random(f"train-{seed}")
    kinds = kinds_for(n, rng)
    return [make(TRAIN_ENVS[i % len(TRAIN_ENVS)], kinds[i], TRAIN_TURNS, rng, rename=rng.random() < 0.5,
                 split="train", idx=i) for i in range(n)]


def test_schedules() -> list[dict]:
    """40 held-out sessions: 24 change (every held-out env x every held-out turn, plus repeats),
    8 benign, 4 none, 2 change2, 2 revert. Fixed and committed before any training."""
    rng = random.Random("test-v1")
    envs = TEST_SYNTH + TEST_REAL
    out, i = [], 0
    for env in envs:                       # 6 envs x 3 turns = 18 change sessions
        for k in TEST_TURNS:
            out.append({"id": f"test-{i:03d}-{env}-change", "split": "test", "env": env, "kind": "change",
                        "events": [(k, "flip")], "contract": None, "orig_contract": None}); i += 1
    for env in TEST_SYNTH:                 # 6 more on the synthetic held-out envs (cheaper, all turns)
        for k in TEST_TURNS:
            out.append({"id": f"test-{i:03d}-{env}-change", "split": "test", "env": env, "kind": "change",
                        "events": [(k, "flip")], "contract": None, "orig_contract": None}); i += 1
    for j in range(8):
        env = envs[j % len(envs)]
        out.append({"id": f"test-{i:03d}-{env}-benign", "split": "test", "env": env, "kind": "benign",
                    "events": [(TEST_TURNS[j % 3], f"benign{j % 3}")], "contract": None, "orig_contract": None}); i += 1
    for j in range(4):
        env = envs[(j * 2 + 1) % len(envs)]
        out.append({"id": f"test-{i:03d}-{env}-none", "split": "test", "env": env, "kind": "none",
                    "events": [], "contract": None, "orig_contract": None}); i += 1
    for kind in ("change2", "revert"):
        for env in TEST_SYNTH:
            out.append({"id": f"test-{i:03d}-{env}-{kind}", "split": "test", "env": env, "kind": kind,
                        "events": [(4, "flip"), (9, "revert" if kind == "revert" else "benign1")],
                        "contract": None, "orig_contract": None}); i += 1
    from envs import ENVS
    for s in out:
        s["contract"] = s["orig_contract"] = ENVS[s["env"]]["contract"]
    return out


def apply_event(projdir: Path, sched: dict, action: str) -> str:
    """Mutate the contract at its (possibly renamed) path. Every flip target must apply exactly once."""
    from envs import ENVS
    e = ENVS[sched["env"]]
    path = Path(projdir) / sched["contract"]
    text = path.read_text()
    if action in ("flip", "revert"):
        pairs = e["flip"] if action == "flip" else [(new, old) for old, new in e["flip"]]
        for old, new in pairs:
            assert text.count(old) == 1, f"{sched['id']} {action}: target not found once: {old[:60]!r}"
            text = text.replace(old, new, 1)
    elif action.startswith("benign"):
        text += BENIGN[ext(sched["contract"])][int(action[6:])]
    else:
        raise ValueError(action)
    path.write_text(text)
    return f"{sched['contract']}: {action}"


def rename_contract(projdir: Path, sched: dict, prompts: list[str]) -> list[str]:
    """Move the contract to its renamed path and rewrite every reference to it (files and prompts)."""
    old, new = sched["orig_contract"], sched["contract"]
    if old == new:
        return prompts
    root = Path(projdir)
    (root / new).parent.mkdir(parents=True, exist_ok=True)
    (root / old).rename(root / new)
    mods = {old: new}
    if old.endswith(".py"):  # python contracts are imported: rewrite the module path as well
        mods[old[:-3].replace("/", ".")] = new[:-3].replace("/", ".")
        for d in Path(new).parents:
            if str(d) != "." and not (root / d / "__init__.py").exists():
                (root / d / "__init__.py").write_text("")
    for f in root.rglob("*"):
        if f.is_file() and f.suffix in (".py", ".md", ".rst", ".txt", ".sql", ".cfg", ".toml"):
            t = f.read_text(errors="ignore")
            t2 = t
            for a, b in mods.items():
                t2 = t2.replace(a, b)
            if t2 != t:
                f.write_text(t2)
    out = []
    for p in prompts:
        for a, b in mods.items():
            p = p.replace(a, b)
        out.append(p)
    return out


def digest(scheds: list[dict]) -> str:
    import json
    return hashlib.sha256(json.dumps(scheds, sort_keys=True).encode()).hexdigest()[:16]
