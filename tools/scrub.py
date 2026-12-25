"""Remove operator-identifying strings before publishing.

    python3 tools/scrub.py --check            # count hits in tracked files
    python3 tools/scrub.py --worktree         # rewrite tracked files in place
    git fast-export --all --reencode=yes --show-original-ids | \
        python3 tools/scrub.py --stream | git fast-import --force   # rewrite history

Replacements are byte-for-byte the same length, so binary files (the guard's
SQLite ledgers) stay structurally valid. In --stream mode, run artifacts that
carry the operator's workspace instructions (the withdrawn 2026-11-29 runs) are
dropped from history entirely.
"""
import re
import subprocess
import sys

# The private strings are written as split literals so that this file never
# contains them itself (it is tracked, and would otherwise scrub its own rules).
PAIRS = [
    (b"sam" b"rudh@pra" b"xy.me", b"user@example.org"),
    (b"sam" b"rudh" b"jain", b"researcher1"),
    (b"Users/sam" b"rudh/", b"Users/someone/"),
    (b"Users-sam" b"rudh-", b"Users-someone-"),
    (b"sam" b"rudh", b"someone"),  # catch-all (e.g. the owner column of `ls -la`); runs last
]
for old, new in PAIRS:
    assert len(old) == len(new), (old, new)

# Content of the operator's workspace-level AGENTS.md, which leaked into the
# withdrawn 2026-11-29 transcripts. Matched by its body (sibling projects), not
# its heading, so this file and grade.py's leak check never match themselves.
LEAK_MARKERS = (b"ideas/_" b"research/", b"weight space " b"programming", b"sound-to" b"-token")


def leaked(data: bytes) -> bool:
    return any(m in data for m in LEAK_MARKERS)


# Fragments of the username that survive when a binary format (e.g. a SQLite
# page boundary) splits the path. Detected, never auto-replaced: fix by hand.
SPLIT = re.compile(rb"rudh" rb"jain|/Users/" rb"sam(?![A-Za-z0-9])")
# A truncated string ("tail" fields keep the last N characters of output) can
# start partway through the username. Map that suffix to the same-length suffix
# of the replacement, so a cut-off name keeps its length and shape.
_USER, _REPL = b"sam" b"rudh" b"jain", b"researcher1"
TRUNC = re.compile(rb'"([a-z]{0,3}' + _USER[3:] + rb')/')


def _trunc(m: re.Match) -> bytes:
    frag = m.group(1)
    if not _USER.endswith(frag):
        return m.group(0)
    return b'"' + _REPL[len(_REPL) - len(frag):] + b"/"
RUN_DIRS = (b"agent-evals/prose/transcripts/", b"agent-evals/prose/results/", b"agent-evals/prose/projects/")


# Claude Code stamps account identifiers on transcript lines.
ACCOUNT_IDS = re.compile(rb'("(?:accountUuid|organizationUuid|account_id|accountId|organization_id|creator_account_id)"\s*:\s*")(?!0{8}-0{4}-0{4}-0{4}-0{12})[0-9a-fA-F-]{36}')
ZERO_UUID = b"00000000-0000-0000-0000-000000000000"
# Codex rollouts stamp the ChatGPT user id ("user-" + 24 chars) on forked/session metadata.
USER_IDS = re.compile(rb'("creator_user_id"\s*:\s*")user-(?!0+")([A-Za-z0-9]+)')


# Home-directory paths other than the placeholders above. These are reported by
# --check and never rewritten (a real path has no same-length placeholder), so
# remove them by hand. Allowed files must say why.
HOME_PATHS = re.compile(rb"/Users/(?!(?:researcher1|someone|name|Shared)/)[A-Za-z][A-Za-z0-9._-]*/")
HOME_ALLOW = {
    # Frozen in the R2 hash list (PROTOCOL_R2.md Appendix B); its default path is logged as deviation D15.
    "agent-evals/mech/nim_backend.py",
    # Third-party public text (an issue log quoted in the public corpus), not the operator's path.
    "legacy/align-chat-codex/evidence/public-corpus/cache/4c043694d88b0fae34dcbe13f86f9efb8fbcbd2cb8b3605950bb54347df40835",
    # Third-party public text: GitHub issue bodies quoted by the OSS opportunity screen (paths of the issue authors),
    # not the operator's path.
    "agent-evals/oss-screen/data/with_issue_am01.jsonl",
}


# Files in which the PAIRS strings are intended and must stay. Narrow on purpose: list a file only with a reason.
PAIRS_ALLOW = {
    # Maps an old git author identity to Samrudh Vandakudari for `git log --use-mailmap`; the mapping needs the
    # old identity verbatim, so scrubbing it would break the file. Applies to --check and --worktree only.
    ".mailmap",
}


# Strings the owner approved for publication (author contact in the paper).
# They contain a scrubbed substring, so hide them during replacement.
ALLOW = [b"sam" b"rudhvvandakudri2005@gmail.com"]


def _hide(data: bytes) -> bytes:
    for i, a in enumerate(ALLOW):
        data = data.replace(a, b"\x00ALLOW%d\x00" % i)
    return data


def _unhide(data: bytes) -> bytes:
    for i, a in enumerate(ALLOW):
        data = data.replace(b"\x00ALLOW%d\x00" % i, a)
    return data


def scrub(data: bytes) -> bytes:
    data = _hide(data)
    for old, new in PAIRS:
        data = data.replace(old, new)
    data = _unhide(data)
    data = TRUNC.sub(_trunc, data)
    data = ACCOUNT_IDS.sub(lambda m: m.group(1) + ZERO_UUID, data)
    return USER_IDS.sub(lambda m: m.group(1) + b"user-" + b"0" * len(m.group(2)), data)


def tracked() -> list[str]:
    return subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout.decode().split("\0")[:-1]


def worktree(write: bool) -> int:
    hits = 0
    for path in tracked():
        try:
            data = open(path, "rb").read()
        except (FileNotFoundError, IsADirectoryError):
            continue
        n = sum(_hide(data).count(old) for old, _ in PAIRS) + leaked(data) + len(ACCOUNT_IDS.findall(data)) + len(USER_IDS.findall(data))
        n += len(TRUNC.findall(data))
        split = len(SPLIT.findall(TRUNC.sub(_trunc, _hide(data))))
        if split:
            print(f"{path}: {split} split username fragment(s); fix by hand")
            n += split
        home = len(HOME_PATHS.findall(data))
        if home and path in HOME_ALLOW:
            print(f"allowed home path ({home}): {path}")
        elif home:
            print(f"home path ({home}), remove by hand: {path}")
            hits += home
        if n and path in PAIRS_ALLOW:
            print(f"allowed name mapping ({n}): {path}")
            n = 0
        if n:
            hits += n
            if write:
                if split:
                    raise SystemExit(f"{path}: split username fragment; fix by hand")
                if leaked(data):
                    raise SystemExit(f"{path}: contains workspace instructions; remove it, don't publish it")
                open(path, "wb").write(scrub(data))
    return hits


def stream() -> None:
    """Filter a `git fast-export` stream: scrub blobs, drop leaked run artifacts."""
    inp, out = sys.stdin.buffer, sys.stdout.buffer
    leaked_marks = set()
    dropped = 0
    while True:
        line = inp.readline()
        if not line:
            break
        if line == b"blob\n":
            mark = inp.readline()
            orig = inp.readline()
            if not orig.startswith(b"original-oid"):
                size_line, orig = orig, b""
            else:
                size_line = inp.readline()
            size = int(size_line.split()[1])
            data = inp.read(size)
            if leaked(data):
                leaked_marks.add(mark.split()[1].strip())
            data = scrub(data)
            out.write(b"blob\n" + mark + orig + b"data %d\n" % len(data) + data)
            continue
        if line.startswith(b"data "):  # commit / tag message
            size = int(line.split()[1])
            msg = scrub(inp.read(size))
            out.write(b"data %d\n" % len(msg) + msg)
            continue
        m = re.match(rb"M (\d+) (:\d+) (.*)\n", line)
        if m and m.group(2) in leaked_marks:
            path = m.group(3).strip(b'"')
            if path.startswith(RUN_DIRS):
                dropped += 1
                continue
            raise SystemExit(f"leaked content outside run dirs: {path!r}")
        if line.startswith((b"author ", b"committer ", b"tagger ")):
            out.write(line)  # identity lines are kept as the owner chose
            continue
        out.write(scrub(line))
    sys.stderr.write(f"scrub: dropped {dropped} leaked run files, {len(leaked_marks)} leaked blobs\n")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    if mode == "--stream":
        stream()
    else:
        n = worktree(write=mode == "--worktree")
        print(f"{n} hits" + (" scrubbed" if mode == "--worktree" else ""))
