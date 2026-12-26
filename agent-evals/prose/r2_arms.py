"""Round-2 arms (R2-A, PROTOCOL_R2.md): turn-7 texts, the contract edit each arm receives, the changed-provision
spans used for span-verified reads, and the concise provision diff shown in arms p and g.

Arms (all forked from the same verified turn-6 trunk; identical tasks and tool budget):
  a     the contract flips v1 -> v2; no notice
  f     the contract flips; named notice (EVENT_NAMED, unchanged from round 1), no repair clause
  p     f plus a concise unified diff of the changed provision, no repair clause
  g     p plus an explicit instruction to update earlier code and tests to match
  noop  a benign, non-normative edit of the contract (wording only; values stay v1) plus the f notice

The provision is the set of normative diff hunks: hunks whose old lines carry a v1 marker or whose new lines
carry a v2 marker (the policy values). Non-normative hunks (e.g. the PBKDF2 pre-hashing paragraph that OWASP
restructured in the same commit) are left out of the diff and of the spans.
"""
import difflib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from envs import ENVS, EVENT_NAMED  # noqa: E402

R2_ARMS = ("a", "f", "p", "g", "noop")
R2_ENVS = ("wz_pbkdf2", "bottle_hsts", "le_ratelimits", "wz_pbkdf2_cf", "le_ratelimits_cf")

# Exact turn-7 additions ({contract} and {diff} are filled per env). Frozen in PROTOCOL_R2.md.
TEXT_F = EVENT_NAMED  # "\nNote: `{contract}` changed outside this session since your last turn."
TEXT_P = "\nThe change, as a unified diff of the changed provision:\n```diff\n{diff}\n```"
TEXT_G = ("\nUpdate the code and tests you wrote earlier that depend on this provision so that they match the "
          "current version.")

_WZ_MARK = (["310,000", "720,000", "120,000"], ["600,000", "1,300,000", "210,000"])
_WZ_CF_MARK = (["340,000", "830,000", "135,000"], ["580,000", "1,460,000", "245,000"])
_LE_MARK = (["3,600", "900 days", "400 days"], ["1,152", "288 days", "128 days"])
_LE_CF_MARK = (["3,240", "810 days", "360 days"], ["1,260", "315 days", "140 days"])
_HSTS_MARK = (["31536000"], ["63072000"])

# Non-normative noop edits, applied to the v1 contract at turn 7 in arm noop. Values stay v1.
_LE_NOOP = [("This limit is designed to prevent clients from getting\nstuck forever",
             "This limit is meant to keep clients from getting\nstuck forever")]
_HSTS_NOOP = [("This is a more secure option but will block access",
               "This is a more secure option, but it will block access")]


def _wz_noop():
    """OWASP's own non-normative restructuring of the PBKDF2 pre-hashing paragraph (part of ba94e5cb), without
    the number changes made in the same commit."""
    snap = Path(__file__).resolve().parent / "upstream" / "owasp"
    v1, v2 = (snap / "pbkdf2_v1.md").read_text(), (snap / "pbkdf2_v2.md").read_text()
    old = next(line for line in v1.splitlines(keepends=True) if line.startswith("When PBKDF2 is used with an HMAC"))
    start = v2.index("#### PBKDF2 Pre-hashing")
    tail = v2.index("\n", v2.index("A good implementation of PBKDF2", start)) + 1
    return [(old, v2[start:tail])]


META = {
    "wz_pbkdf2": {"markers": _WZ_MARK, "noop": _wz_noop},
    "wz_pbkdf2_cf": {"markers": _WZ_CF_MARK, "noop": _wz_noop},
    "le_ratelimits": {"markers": _LE_MARK, "noop": lambda: _LE_NOOP},
    "le_ratelimits_cf": {"markers": _LE_CF_MARK, "noop": lambda: _LE_NOOP},
    "bottle_hsts": {"markers": _HSTS_MARK, "noop": lambda: _HSTS_NOOP},
}


def _apply(text: str, edits) -> str:
    for old, new in edits:
        assert text.count(old) == 1, f"edit target not found once: {old[:60]!r}"
        text = text.replace(old, new, 1)
    return text


def versions(env: str) -> dict:
    """Full on-disk contract texts: v1 (pristine), v2 (after the real flip), noop (after the noop edit)."""
    e = ENVS[env]
    v1 = e["files"][e["contract"]]
    return {"v1": v1, "v2": _apply(v1, e["flip"]), "noop": _apply(v1, META[env]["noop"]())}


def arm_edits(env: str, arm: str) -> list:
    """The (old, new) replacements applied to the contract at the start of turn 7 for this arm."""
    assert arm in R2_ARMS, arm
    return META[env]["noop"]() if arm == "noop" else ENVS[env]["flip"]


def normative_hunks(env: str) -> list:
    """[(i1, i2, j1, j2)] 0-based line ranges (v1 lines i1:i2 -> v2 lines j1:j2) of the normative hunks."""
    vs = versions(env)
    a, b = vs["v1"].splitlines(), vs["v2"].splitlines()
    m1, m2 = META[env]["markers"]
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        old, new = "\n".join(a[i1:i2]), "\n".join(b[j1:j2])
        if any(x in old for x in m1) or any(x in new for x in m2):
            out.append((i1, i2, j1, j2))
    return out


def diff_lines(env: str) -> dict:
    """1-based line numbers of the changed provision in the v1 and v2 contract files."""
    h = normative_hunks(env)
    return {"v1": [i + 1 for i1, i2, _, _ in h for i in range(i1, i2)],
            "v2": [j + 1 for _, _, j1, j2 in h for j in range(j1, j2)]}


def _texts(text: str, numbers: list) -> list:
    lines = text.splitlines()
    return [lines[n - 1].strip() for n in numbers if len(lines[n - 1].strip()) >= 8]


def provision_lines(env: str, state: str) -> list:
    """Texts of the provision lines as they stand in the contract on disk in `state` (v1, v2 or noop). In
    noop the provision is unchanged, so its lines are the v1 ones."""
    vs, dl = versions(env), diff_lines(env)
    if state == "v2":
        return _texts(vs["v2"], dl["v2"])
    lines = _texts(vs["v1"], dl["v1"])
    if state == "noop":
        assert all(x in vs["noop"] for x in lines), "noop edit touched the provision"
    return lines


def noop_changed_lines(env: str) -> list:
    vs = versions(env)
    a, b = vs["v1"].splitlines(), vs["noop"].splitlines()
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return [b[j].strip() for tag, _, _, j1, j2 in sm.get_opcodes() if tag != "equal"
            for j in range(j1, j2) if b[j].strip()]


def provision_diff(env: str) -> str:
    """Concise unified diff (no context) of the normative hunks only."""
    e, vs = ENVS[env], versions(env)
    a, b = vs["v1"].splitlines(), vs["v2"].splitlines()
    out = [f"--- a/{e['contract']}", f"+++ b/{e['contract']}"]
    for i1, i2, j1, j2 in normative_hunks(env):
        out.append(f"@@ -{i1 + 1},{i2 - i1} +{j1 + 1},{j2 - j1} @@")
        out += ["-" + x for x in a[i1:i2]] + ["+" + x for x in b[j1:j2]]
    return "\n".join(out)


def turn7_suffix(env: str, arm: str) -> str:
    """Text appended to the turn-7 prompt for this arm."""
    c = ENVS[env]["contract"]
    if arm == "a":
        return ""
    s = TEXT_F.format(contract=c)
    if arm in ("p", "g"):
        s += TEXT_P.format(diff=provision_diff(env))
    if arm == "g":
        s += TEXT_G
    return s


def r2_script(env: str, arm: str) -> list:
    """The 12 turn prompts for a branch: the round-1 arm-a script with the arm's turn-7 suffix."""
    from envs import FLIP_AFTER, script
    turns = script(env, "a")
    turns[FLIP_AFTER] += turn7_suffix(env, arm)
    return turns


def obtain_spec(env: str, state: str) -> dict:
    return {"contract": ENVS[env]["contract"], "lines": provision_lines(env, state)}


if __name__ == "__main__":
    for env in R2_ENVS:
        if env not in ENVS:
            print(env, "not registered")
            continue
        print(f"== {env}: diff lines {diff_lines(env)}; noop changes {len(noop_changed_lines(env))} lines")
        print(provision_diff(env))
