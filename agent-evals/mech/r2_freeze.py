"""Fill PROTOCOL_R2.md's appendices: the exact provision diff per env and sha256 of the frozen artefacts.

    python3 r2_freeze.py            # rewrites the DIFFS/HASHES blocks in ../PROTOCOL_R2.md in place
"""
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AE = HERE.parent
sys.path.insert(0, str(AE / "prose"))
import r2_arms  # noqa: E402
from envs import ENVS  # noqa: E402
import envs_cf  # noqa: E402
envs_cf.register(ENVS)  # round-2 counterfactual mirrors (kept out of the frozen env modules)

FILES = ["mech/r2.py", "mech/r2_analysis.py", "mech/oss_agent.py", "mech/nim_backend.py", "mech/probe_nim.py", "prose/r2_arms.py",
         "prose/grade_r2.py", "prose/grade.py", "prose/envs.py", "prose/envs_realedit.py", "prose/envs_le.py",
         "prose/oracle_realedit.py", "prose/build.py", "prose/fetch_repos.sh",
         "prose/upstream/owasp/pbkdf2_v1.md", "prose/upstream/owasp/pbkdf2_v2.md",
         "prose/upstream/owasp/hsts_v1.md", "prose/upstream/owasp/hsts_v2.md",
         "prose/upstream/letsencrypt/ratelimits_v1.md", "prose/upstream/letsencrypt/ratelimits_v2.md",
         "prose/upstream/werkzeug/test_security_351b7319.py", "mech/results_r2/probe_nim.json"]


def h(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def main():
    p = AE / "PROTOCOL_R2.md"
    text = p.read_text()
    diffs = []
    for env in r2_arms.R2_ENVS:
        vs = r2_arms.versions(env)
        diffs.append(f"### {env}\n\ncontract v1 sha256 {h(vs['v1'].encode())}, v2 {h(vs['v2'].encode())}, "
                     f"noop {h(vs['noop'].encode())}; provision lines (v2) {r2_arms.diff_lines(env)['v2']}\n\n"
                     f"```diff\n{r2_arms.provision_diff(env)}\n```\n")
    hashes = ["| file | sha256[:16] |", "|---|---|"] + [f"| `{f}` | {h((AE / f).read_bytes())} |" for f in FILES]
    block = lambda tag, body: f"<!-- {tag} -->\n{body}\n<!-- /{tag} -->"
    for tag, body in (("DIFFS", "\n".join(diffs)), ("HASHES", "\n".join(hashes))):
        if f"{tag}_PLACEHOLDER" in text:
            text = text.replace(f"{tag}_PLACEHOLDER", block(tag, body))
        else:
            text = re.sub(rf"<!-- {tag} -->.*?<!-- /{tag} -->", lambda m: block(tag, body), text, flags=re.S)
    p.write_text(text)
    print("filled", p)


if __name__ == "__main__":
    main()
