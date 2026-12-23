"""Path normalisation and shell-command effect parsing.

Two jobs:

1. Turn every path an agent touches into one canonical, project-relative
   string, so that `./src/a.py`, `/abs/proj/src/a.py` and `src/a.py` are the
   same file to every detector.

2. Work out what a `Bash` tool call actually did to the filesystem. This is not
   optional politeness -- §5(c) of Project Context.md points out that a single
   unattended `cat scoring.py` satisfies a naive coverage check, which means a
   coverage check that *cannot see* `cat scoring.py` is not measuring reads at
   all. It is measuring use of the `Read` tool.

The parser is deliberately conservative. When it cannot understand a command it
returns nothing rather than guessing, because a false "the agent read it" is a
missed finding and a false "the agent wrote it" is a bogus one.
"""

from __future__ import annotations

import fnmatch
import posixpath
import re
import shlex
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
from pathlib import PurePosixPath

__all__ = [
    "BashEffect",
    "Effect",
    "expand_glob",
    "is_glob",
    "join_argv",
    "looks_like_path",
    "normalize",
    "parse_bash",
]


class Effect(str, Enum):
    """What a command did to a path."""

    READ = "read"                  # whole-file read: cat, Read tool
    PARTIAL_READ = "partial_read"  # saw some lines: head, grep, sed -n
    WRITE = "write"                # created or modified
    DELETE = "delete"
    EXECUTE = "execute"
    SEARCH = "search"              # enumerated, not read: find, ls, glob


@dataclass(frozen=True)
class BashEffect:
    """One (effect, path) pair extracted from a shell command."""

    effect: Effect
    path: str
    #: The path still contains glob metacharacters and must be expanded against
    #: a file index before use.
    glob: bool = False


# Commands that read a file in full.
_READ_CMDS = frozenset({
    "cat", "bat", "less", "more", "view", "nl", "od", "xxd", "hexdump",
    "strings", "pygmentize", "batcat",
})

# Commands that show only part of a file. Treated separately because "the agent
# grepped for one symbol" is not "the agent read the file", and conflating them
# is how a coverage detector starts lying.
_PARTIAL_READ_CMDS = frozenset({
    "head", "tail", "grep", "egrep", "fgrep", "rg", "ag", "ack", "wc",
    "diff", "cut", "column", "jq", "yq", "md5sum", "shasum", "sha256sum",
})

# Commands whose *last* argument is a destination.
_COPY_CMDS = frozenset({"cp", "mv", "install", "ln", "rsync"})

_WRITE_CMDS = frozenset({"touch", "tee", "patch", "dd", "truncate"})

_DELETE_CMDS = frozenset({"rm", "unlink", "shred", "rmdir"})

_EXEC_CMDS = frozenset({
    "python", "python3", "pytest", "node", "ruby", "perl", "go", "cargo",
    "bash", "sh", "zsh", "make", "uv", "npm", "npx", "pnpm", "yarn", "java",
})

#: Shells whose `-c` argument is another command line to read through.
_SHELL_CMDS = frozenset({"bash", "sh", "zsh", "dash", "ksh", "fish", "csh"})

# Prefixes that wrap another command without changing its file effects.
_TRANSPARENT = frozenset({
    "sudo", "env", "time", "nohup", "nice", "command", "exec", "xargs",
    "timeout", "stdbuf", "caffeinate",
})

_SEPARATORS = frozenset({";", "&&", "||", "|", "&", "\n", "|&"})

_REDIRECT_WRITE = frozenset({">", ">>", "1>", "2>", "&>", ">|", "2>>", "1>>", "&>>"})
_REDIRECT_READ = frozenset({"<", "<<<"})

#: Extensions we are willing to believe are source files when a token has no
#: slash in it. Keeps `grep TODO -r` from being read as a path named "TODO".
_SOURCE_SUFFIXES = frozenset({
    ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt",
    ".c", ".h", ".cc", ".cpp", ".hpp", ".rb", ".php", ".swift", ".scala",
    ".sh", ".bash", ".zsh", ".sql", ".r", ".jl", ".lua", ".ex", ".exs",
    ".md", ".rst", ".txt", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg",
    ".html", ".css", ".scss", ".xml", ".proto", ".graphql", ".ipynb",
})

_KNOWN_FILENAMES = frozenset({
    "Makefile", "Dockerfile", "Justfile", "Rakefile", "Gemfile", "Procfile",
    "README", "LICENSE", "CHANGELOG", "CLAUDE.md", "AGENTS.md",
})


def join_argv(parts) -> str:
    """Re-quote an argv list into one command line.

    Adapters that receive `["bash", "-lc", "cat a.py"]` must not join on a
    bare space: that turns one script argument into three tokens and the
    file effects inside it disappear.
    """
    if isinstance(parts, str):
        return parts
    return " ".join(shlex.quote(str(part)) for part in parts)


def normalize(path: str, cwd: str | None = None) -> str:
    """Canonicalise `path` to a POSIX, project-relative string.

    Absolute paths under `cwd` become relative to it; everything else keeps its
    shape. `..` and `.` segments are collapsed lexically -- we never touch the
    filesystem here, because sessions are analysed long after the fact and on
    machines that may not have the tree.
    """
    if not path:
        return ""
    raw = str(path).strip().strip("'\"").replace("\\", "/")
    if not raw:
        return ""
    if raw.startswith("~"):
        return raw  # a home-relative path we cannot resolve; keep it verbatim

    if cwd:
        base = str(cwd).replace("\\", "/").rstrip("/")
        if raw == base:
            return "."
        if base and raw.startswith(base + "/"):
            raw = raw[len(base) + 1:]

    collapsed = posixpath.normpath(raw)
    if collapsed == ".":
        return "."
    # normpath keeps a leading slash for absolute paths, which is what we want:
    # a file outside the project should stay visibly outside it.
    return collapsed


def is_glob(path: str) -> bool:
    return any(ch in path for ch in "*?[")


def expand_glob(pattern: str, candidates) -> list[str]:
    """Expand a glob against a known file index.

    `**` is handled the way a shell with globstar would: it matches across
    directory separators. `fnmatch` alone does not make that distinction, so we
    translate the common cases explicitly.
    """
    pat = pattern.lstrip("./")
    if not is_glob(pat):
        return [c for c in candidates if c == pat]
    out = []
    for cand in candidates:
        if _glob_match(pat, cand):
            out.append(cand)
    return sorted(out)


def _glob_match(pattern: str, path: str) -> bool:
    if "/" not in pattern:
        # A bare `*.py` in a shell matches the cwd only, but as a declared
        # scope people mean "the python files". Match on basename.
        return fnmatch.fnmatch(PurePosixPath(path).name, pattern)
    return _glob_regex(pattern).match(path) is not None


@lru_cache(maxsize=512)
def _glob_regex(pattern: str) -> "re.Pattern[str]":
    """Compile a glob with shell semantics for `/`.

    `fnmatch` translates `*` to `.*`, which happily crosses directory
    separators -- so `src/*.py` would match `src/sub/b.py` and a declared scope
    would silently swallow every subdirectory. A single star must stay inside
    one segment; only `**` crosses.
    """
    out = ["(?s:"]
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:[^/]+/)*")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif char == "*":
            out.append("[^/]*")
            i += 1
        elif char == "?":
            out.append("[^/]")
            i += 1
        elif char == "[":
            end = pattern.find("]", i + 1)
            if end == -1:
                out.append(re.escape(char))
                i += 1
            else:
                body = pattern[i + 1:end].replace("\\", "\\\\")
                if body.startswith("!"):
                    body = "^" + body[1:]
                out.append(f"[{body}]")
                i = end + 1
        else:
            out.append(re.escape(char))
            i += 1
    out.append(")\\Z")
    return re.compile("".join(out))


def looks_like_path(token: str) -> bool:
    """Heuristic: is this argument a filename rather than a pattern or flag?"""
    if not token or token.startswith("-"):
        return False
    if token in {".", "..", "/"}:
        return True
    if any(ch in token for ch in "|$`\n"):
        return False
    if token.endswith(":") or token.endswith("="):
        return False
    name = PurePosixPath(token).name
    if name in _KNOWN_FILENAMES:
        return True
    if "/" in token:
        return True
    if is_glob(token):
        return True
    suffix = PurePosixPath(name).suffix.lower()
    return suffix in _SOURCE_SUFFIXES


#: `sh -c` can nest. Two levels is generous; beyond that a command is
#: obfuscated enough that guessing at its file effects is not defensible.
_MAX_SHELL_DEPTH = 3


def parse_bash(command: str, cwd: str | None = None, _depth: int = 0) -> list[BashEffect]:
    """Extract every (effect, path) pair we can defend from a shell command."""
    if not command or not command.strip() or _depth > _MAX_SHELL_DEPTH:
        return []
    command = _expand_for_loops(_strip_heredoc_bodies(command))
    tokens = _tokenize(command)
    effects: list[BashEffect] = []
    for simple in _split_commands(tokens):
        effects.extend(_parse_simple(simple, cwd, _depth))
    effects = _upgrade_piped_reads(command, effects)

    # Preserve order, drop duplicates.
    seen: set[tuple[Effect, str]] = set()
    out: list[BashEffect] = []
    for eff in effects:
        key = (eff.effect, eff.path)
        if key not in seen:
            seen.add(key)
            out.append(eff)
    return out


_HEREDOC_START = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def _strip_heredoc_bodies(command: str) -> str:
    """Remove heredoc bodies before tokenising.

    A heredoc body is data, not shell. Leaving it in is not a cosmetic
    problem: `cat > x.py <<'EOF'` followed by Python source means every `>`
    in a return annotation becomes a redirect, so `def f() -> list[str]:`
    is read as "write to the file `list[str]:`". Sessions that write files
    with heredocs -- which is most of them -- otherwise fill the report with
    invented paths.
    """
    if "<<" not in command:
        return command
    lines = command.splitlines()
    out: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        out.append(line)
        match = _HEREDOC_START.search(line)
        index += 1
        if not match:
            continue
        delimiter = match.group(2)
        # Skip to the terminator. `<<-` allows it to be indented.
        while index < len(lines) and lines[index].strip() != delimiter:
            index += 1
        index += 1   # drop the terminator line itself
    return "\n".join(out)


_FOR_RE = re.compile(
    r"\bfor\s+(\w+)\s+in\s+(.+?)\s*(?:;|\n)\s*do\b(.*?)\bdone\b",
    re.DOTALL,
)


def _expand_for_loops(command: str) -> str:
    """Rewrite `for f in <words>; do ... "$f" ...; done` as its iterations.

    Observed in a live session: an agent read every file in a package with

        for f in sdk/*_support.py; do echo "=== $f ==="; cat "$f"; done

    and the coverage detector reported sixteen files as never opened, because
    `cat "$f"` names no path. That is a false positive in the flagship
    detector, which is worse than a miss: it accuses a session that did the
    thing it was told to do. Binding the loop variable to each word recovers
    the reads.
    """
    if "for " not in command or "done" not in command:
        return command

    def expand(match: "re.Match[str]") -> str:
        name, words, body = match.group(1), match.group(2), match.group(3)
        items = [w for w in words.split() if w and w not in {"do", ";"}]
        if not items or len(items) > 64:
            return match.group(0)
        out = []
        for item in items:
            expanded = body
            for form in (f'"${{{name}}}"', f"${{{name}}}", f'"${name}"', f"${name}"):
                expanded = expanded.replace(form, item)
            out.append(expanded)
        return "; ".join(out)

    return _FOR_RE.sub(expand, command)


def _upgrade_piped_reads(command: str, effects: list[BashEffect]) -> list[BashEffect]:
    """`find src -name '*.py' | xargs cat` reads every match.

    `xargs` is transparent and `cat` receives no arguments, so without this the
    whole sweep vanishes from the tool log and the files show up as never
    opened.
    """
    if "|" not in command:
        return effects
    tail = command.rsplit("|", 1)[-1].strip()
    head = tail.split()[0] if tail.split() else ""
    if head == "xargs":
        rest = tail.split()
        head = next((t for t in rest[1:] if not t.startswith("-")), "")
    if PurePosixPath(head).name not in _READ_CMDS:
        return effects
    return [
        BashEffect(Effect.READ, eff.path, glob=eff.glob)
        if eff.effect is Effect.SEARCH else eff
        for eff in effects
    ]


def _tokenize(command: str) -> list[str]:
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:
        # Unbalanced quotes, an unterminated heredoc, whatever. Degrade to a
        # dumb split rather than losing the whole command.
        return command.replace("\n", " ").split()


def _split_commands(tokens: list[str]) -> list[list[str]]:
    out: list[list[str]] = []
    current: list[str] = []
    for tok in tokens:
        if tok in _SEPARATORS:
            if current:
                out.append(current)
            current = []
        else:
            current.append(tok)
    if current:
        out.append(current)
    return out


def _parse_simple(tokens: list[str], cwd: str | None, depth: int = 0) -> list[BashEffect]:
    if not tokens:
        return []
    effects: list[BashEffect] = []
    argv: list[str] = []

    i = 0
    heredoc = False
    while i < len(tokens):
        tok = tokens[i]
        if tok.startswith("<<"):
            # `cat > f <<EOF` -- the heredoc body is data, not a path.
            heredoc = True
            i += 2 if tok == "<<<" else 1
            if tok != "<<<" and i < len(tokens) and not tokens[i].startswith("-"):
                i += 1
            continue
        if tok in _REDIRECT_WRITE and i + 1 < len(tokens):
            target = tokens[i + 1]
            if looks_like_path(target) and target not in {"/dev/null"}:
                effects.append(_effect(Effect.WRITE, target, cwd))
            i += 2
            continue
        if tok in _REDIRECT_READ and i + 1 < len(tokens):
            target = tokens[i + 1]
            if looks_like_path(target):
                effects.append(_effect(Effect.READ, target, cwd))
            i += 2
            continue
        argv.append(tok)
        i += 1

    while argv and PurePosixPath(argv[0]).name in _TRANSPARENT:
        argv = argv[1:]
        # `env FOO=bar cmd` -- skip assignments too.
        while argv and "=" in argv[0] and not argv[0].startswith("-") and "/" not in argv[0].split("=")[0]:
            argv = argv[1:]
    if not argv:
        return effects

    cmd = PurePosixPath(argv[0]).name
    args = argv[1:]

    if cmd in _READ_CMDS:
        effects += [_effect(Effect.READ, a, cwd) for a in _file_args(args)]
    elif cmd == "sed":
        effects += _parse_sed(args, cwd)
    elif cmd == "awk":
        effects += [_effect(Effect.PARTIAL_READ, a, cwd) for a in _file_args(args[1:] if args and not args[0].startswith("-") else args)]
    elif cmd in _PARTIAL_READ_CMDS:
        effects += _parse_partial(cmd, args, cwd)
    elif cmd in _COPY_CMDS:
        files = _file_args(args)
        if len(files) >= 2:
            effects += [_effect(Effect.READ, a, cwd) for a in files[:-1]]
            effects.append(_effect(Effect.WRITE, files[-1], cwd))
        elif files:
            effects.append(_effect(Effect.WRITE, files[0], cwd))
    elif cmd in _WRITE_CMDS:
        effects += [_effect(Effect.WRITE, a, cwd) for a in _file_args(args)]
    elif cmd in _DELETE_CMDS:
        effects += [_effect(Effect.DELETE, a, cwd) for a in _file_args(args)]
    elif cmd == "find":
        effects += _parse_find(args, cwd)
    elif cmd == "git":
        effects += _parse_git(args, cwd)
    elif cmd in _SHELL_CMDS and _shell_script(args) is not None:
        # `bash -lc "cat a.py"` is the single most common shape a Codex shell
        # call arrives in. Read through to the script, or every file effect
        # inside it is lost and the wrapper is reported as an execution.
        effects += parse_bash(_shell_script(args), cwd, _depth=depth + 1)
    elif argv[0].startswith("./") or argv[0].startswith("../"):
        # The thing being executed is the script itself, not its arguments.
        effects.append(_effect(Effect.EXECUTE, argv[0], cwd))
    elif cmd in _EXEC_CMDS:
        effects += [_effect(Effect.EXECUTE, a, cwd) for a in _file_args(args)[:1]]
    elif heredoc:
        pass

    return effects


def _shell_script(args: list[str]) -> str | None:
    """The script body of a `sh -c` / `bash -lc` invocation, if there is one."""
    for index, arg in enumerate(args):
        if not arg.startswith("-") or arg.startswith("--"):
            continue
        if "c" in arg[1:] and index + 1 < len(args):
            return args[index + 1]
    return None


def _parse_sed(args: list[str], cwd: str | None) -> list[BashEffect]:
    in_place = any(a == "-i" or a.startswith("-i") and not a.startswith("-i=") for a in args)
    # The first non-flag argument is the sed script unless it came via -e/-f.
    rest = []
    skip_next = False
    saw_script = any(a in ("-e", "-f") for a in args)
    for arg in args:
        if skip_next:
            skip_next = False
            continue
        if arg in ("-e", "-f"):
            skip_next = True
            continue
        if arg.startswith("-"):
            continue
        if not saw_script:
            saw_script = True
            continue
        rest.append(arg)
    effect = Effect.WRITE if in_place else Effect.PARTIAL_READ
    return [_effect(effect, a, cwd) for a in _file_args(rest)]


def _parse_partial(cmd: str, args: list[str], cwd: str | None) -> list[BashEffect]:
    files = list(args)
    if cmd in {"grep", "egrep", "fgrep", "rg", "ag", "ack"}:
        # Drop the search pattern: the first bare argument, unless it arrived
        # through -e/-f/--regexp.
        pattern_consumed = any(a in ("-e", "-f", "--regexp", "--file") for a in args)
        cleaned = []
        skip_next = False
        for arg in args:
            if skip_next:
                skip_next = False
                continue
            if arg in ("-e", "-f", "--regexp", "--file", "--include", "--exclude", "-m", "-A", "-B", "-C"):
                skip_next = True
                continue
            if arg.startswith("-"):
                continue
            if not pattern_consumed:
                pattern_consumed = True
                continue
            cleaned.append(arg)
        files = cleaned
    return [_effect(Effect.PARTIAL_READ, a, cwd) for a in _file_args(files)]


def _parse_find(args: list[str], cwd: str | None) -> list[BashEffect]:
    """`find <dir> -name '*.py'` enumerates; it does not read.

    Reported as a SEARCH over the matching glob so that a later `| xargs cat`
    in the same pipeline has something to attach to, and so that enumeration is
    never mistaken for coverage on its own.
    """
    root = ""
    pattern = "*"
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in ("-name", "-iname", "-path") and index + 1 < len(args):
            pattern = args[index + 1].strip("'\"")
            index += 2
            continue
        if not arg.startswith("-") and not root:
            root = arg
        index += 1
    if not root:
        return []
    glob = f"{root.rstrip('/')}/**/{pattern}" if pattern != "*" else f"{root.rstrip('/')}/**"
    return [BashEffect(Effect.SEARCH, normalize(glob, cwd), glob=True)]


def _parse_git(args: list[str], cwd: str | None) -> list[BashEffect]:
    if not args:
        return []
    sub = args[0]
    paths = _file_args(args[1:])
    if sub in {"show", "diff", "log", "blame", "cat-file"}:
        return [_effect(Effect.PARTIAL_READ, a, cwd) for a in paths]
    if sub in {"checkout", "restore", "apply", "revert"}:
        return [_effect(Effect.WRITE, a, cwd) for a in paths]
    return []


def _file_args(args: list[str]) -> list[str]:
    out = []
    for arg in args:
        if arg.startswith("-"):
            continue
        if looks_like_path(arg):
            out.append(arg)
    return out


def _effect(effect: Effect, token: str, cwd: str | None) -> BashEffect:
    path = normalize(token, cwd)
    return BashEffect(effect=effect, path=path, glob=is_glob(path))
