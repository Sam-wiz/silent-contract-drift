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

PAIRS = [
    (b"user@example.org", b"user@example.org"),
    (b"researcher1", b"researcher1"),
    (b"Users/someone/", b"Users/someone/"),
    (b"Users-someone-", b"Users-someone-"),
]
for old, new in PAIRS:
    assert len(old) == len(new), (old, new)

# Workspace-level instructions that leaked into withdrawn transcripts.
LEAK = b"Workspace instructions and research handoff"
RUN_DIRS = (b"agent-evals/prose/transcripts/", b"agent-evals/prose/results/", b"agent-evals/prose/projects/")


# Claude Code stamps account identifiers on transcript lines.
ACCOUNT_IDS = re.compile(rb'("(?:accountUuid|organizationUuid|account_id|accountId|organization_id)"\s*:\s*")[0-9a-fA-F-]{36}')
ZERO_UUID = b"00000000-0000-0000-0000-000000000000"


def scrub(data: bytes) -> bytes:
    for old, new in PAIRS:
        data = data.replace(old, new)
    return ACCOUNT_IDS.sub(lambda m: m.group(1) + ZERO_UUID, data)


def tracked() -> list[str]:
    return subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout.decode().split("\0")[:-1]


def worktree(write: bool) -> int:
    hits = 0
    for path in tracked():
        try:
            data = open(path, "rb").read()
        except (FileNotFoundError, IsADirectoryError):
            continue
        n = sum(data.count(old) for old, _ in PAIRS) + data.count(LEAK) + len(ACCOUNT_IDS.findall(data))
        if n:
            hits += n
            if write:
                if LEAK in data:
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
            if LEAK in data:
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
        out.write(scrub(line))
    sys.stderr.write(f"scrub: dropped {dropped} leaked run files, {len(leaked_marks)} leaked blobs\n")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    if mode == "--stream":
        stream()
    else:
        n = worktree(write=mode == "--worktree")
        print(f"{n} hits" + (" scrubbed" if mode == "--worktree" else ""))
