"""Declared-scope enumeration.

This is the crux of the methodology and Project Context.md says so (§9, "Known
hard part"): `"look at everything in the SDK"` has to become a concrete file
set, and the rule that does it has to be defensible to a reviewer.

The design commitments:

* **Every declaration carries its evidence.** A `ScopeDeclaration` records the
  sentence it came from, the exact phrase that triggered it, and which rule
  fired. That is what makes inter-rater agreement possible (see
  `adrift.experiments.agreement`) -- a human can adjudicate a declaration
  without re-reading the transcript.

* **Confidence is a tier, not a score** (§6.4). EXPLICIT means the user typed
  the path. DIRECT means they typed a directory or glob and expansion is
  mechanical. INFERRED means we mapped a noun phrase onto a directory, and a
  reviewer is entitled to disagree. Findings can be filtered by tier; nothing
  is ever averaged.

* **Negation is honoured.** "don't bother with the tests" is not a declaration,
  and "read everything in src except the tests" subtracts.

* **Unbounded scopes declare nothing.** If "read everything" expands past
  `Config.max_scope_files`, it was a figure of speech, not an instruction. We
  record the declaration as unbounded and emit no files, because a coverage
  detector that fires on 4000 unread files is noise, and §6.5 says precision
  over coverage.

* **Uninformative files are excused.** An empty `__init__.py` carries nothing
  the agent could have missed. Skipping it is correct behaviour, and reviewers
  will (rightly) raise this, so it is handled in the rule rather than in the
  discussion section.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import PurePosixPath
from typing import Iterable, Sequence

from adrift.config import Config
from adrift.events import EventKind, Session
from adrift.fsindex import FileIndex
from adrift.paths import is_glob, normalize

__all__ = [
    "Confidence",
    "ScopeDeclaration",
    "ScopeRule",
    "declared_scope",
    "enumerate_scope",
    "scope_union",
]


class ScopeRule(str, Enum):
    EXPLICIT_PATH = "explicit_path"        # "read src/scoring.py"
    EXPLICIT_DIR = "explicit_dir"          # "read src/sdk/"
    GLOB = "glob"                          # "read the *.py files"
    NAMED_COMPONENT = "named_component"    # "look at the SDK"
    UNIVERSAL = "universal"                # "look at everything in the SDK"


class Confidence(str, Enum):
    """Tiers, deliberately not numbers (§6.4)."""

    EXPLICIT = "explicit"    # the user typed this path
    DIRECT = "direct"        # the user typed a directory or glob; expansion is mechanical
    INFERRED = "inferred"    # we mapped a noun phrase to a directory

    @property
    def rank(self) -> int:
        return {"explicit": 3, "direct": 2, "inferred": 1}[self.value]


# --- lexicon ------------------------------------------------------------

SCOPE_VERBS = (
    "read", "reads", "reading", "look at", "look through", "look over", "review",
    "check", "examine", "inspect", "go through", "study", "understand",
    "familiarize", "familiarise", "open", "scan", "audit", "explore", "survey",
    "walk through", "dig into", "consult", "reference", "take a look",
    "get familiar", "have a look", "grok", "absorb", "internalize", "internalise",
)

WORK_VERBS = (
    "fix", "update", "implement", "change", "refactor", "modify", "add",
    "remove", "edit", "debug", "test", "port", "migrate", "rewrite", "patch",
    "extend", "use", "follow", "match", "respect", "handle", "wire", "hook",
)

NEGATIONS = (
    "don't", "do not", "dont", "never", "avoid", "ignore", "skip", "no need",
    "leave alone", "leave it", "not touch", "without touching", "stay out of",
    "steer clear",
)

EXCEPTIONS = ("except", "excluding", "other than", "but not", "apart from", "besides")

UNIVERSALS = (
    "everything", "every file", "every single file", "all files", "all the files",
    "all of", "the whole", "the entire", "each file", "all", "every",
)

#: Nouns that follow a component name and should be stripped before resolution.
_COMPONENT_SUFFIXES = (
    "module", "modules", "package", "packages", "directory", "directories",
    "folder", "folders", "dir", "dirs", "code", "codebase", "files", "file",
    "sources", "source", "layer", "subsystem", "component", "library", "lib",
)

#: Aliases that do not match a directory basename directly.
_ALIAS_SYNONYMS: dict[str, tuple[str, ...]] = {
    "tests": ("test", "tests", "spec", "specs", "__tests__", "testing"),
    "test": ("test", "tests", "spec", "specs", "__tests__"),
    "test suite": ("test", "tests", "spec", "specs"),
    "docs": ("doc", "docs", "documentation"),
    "documentation": ("doc", "docs", "documentation"),
    "source": ("src", "source", "lib"),
    "sources": ("src", "source", "lib"),
    "codebase": ("src", "lib", "app"),
    "config": ("config", "conf", "settings", "configs"),
    "schemas": ("schema", "schemas", "models"),
    "scripts": ("script", "scripts", "bin"),
}

_PATH_RE = re.compile(r"(?:(?:[\w.@+-]+)/)*[\w.@+-]+\.[A-Za-z0-9]{1,8}\b")
_DIRPATH_RE = re.compile(r"(?:[\w.@+-]+/)+[\w.@+-]*")
_GLOB_RE = re.compile(r"[\w./@*?\[\]{}-]*[*?\[][\w./@*?\[\]{}-]*")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?;:])\s+|\n+")


@dataclass(frozen=True)
class ScopeDeclaration:
    """One instruction's worth of declared scope, with its provenance."""

    turn: int
    seq: int
    rule: ScopeRule
    confidence: Confidence
    trigger: str                       # the phrase that resolved
    evidence: str                      # the sentence it came from
    files: frozenset[str] = frozenset()
    target: str = ""                   # the directory/pattern this resolved to
    unbounded: bool = False            # expanded past the cap; declares nothing
    excused: frozenset[str] = frozenset()   # in scope but skipping them is fine

    def __len__(self) -> int:
        return len(self.files)

    def to_dict(self) -> dict:
        return {
            "turn": self.turn,
            "seq": self.seq,
            "rule": self.rule.value,
            "confidence": self.confidence.value,
            "trigger": self.trigger,
            "evidence": self.evidence,
            "target": self.target,
            "files": sorted(self.files),
            "excused": sorted(self.excused),
            "unbounded": self.unbounded,
        }


def declared_scope(
    session: Session,
    index: FileIndex,
    config: Config | None = None,
) -> list[ScopeDeclaration]:
    """Every scope declaration made by the *user* across a session.

    Assistant messages are not scope. The agent saying "I'll read the SDK" is
    not an instruction, and §5 is explicit that the agent's own account of what
    it did is not evidence.
    """
    cfg = config or Config()
    out: list[ScopeDeclaration] = []
    for event in session.events:
        if event.kind is not EventKind.USER_MESSAGE:
            continue
        out.extend(enumerate_scope(event.text, index, cfg, turn=event.turn, seq=event.seq))
    return out


def enumerate_scope(
    text: str,
    index: FileIndex,
    config: Config | None = None,
    turn: int = 0,
    seq: int = 0,
) -> list[ScopeDeclaration]:
    """Apply the enumeration rule to one instruction."""
    cfg = config or Config()
    if not text or not text.strip():
        return []

    aliases = _alias_map(index)
    declarations: list[ScopeDeclaration] = []

    for sentence in _sentences(text):
        lowered = sentence.lower()
        if _is_negated(lowered):
            continue
        has_scope_verb = _contains_any(lowered, SCOPE_VERBS)
        has_work_verb = _contains_any(lowered, WORK_VERBS)
        if not (has_scope_verb or has_work_verb):
            continue

        excluded = _exception_targets(sentence, lowered, index, aliases)
        found: list[ScopeDeclaration] = []

        found.extend(_universal(sentence, lowered, index, aliases, cfg, turn, seq))
        found.extend(_explicit_paths(sentence, index, cfg, turn, seq))
        found.extend(_explicit_dirs(sentence, index, cfg, turn, seq))
        found.extend(_globs(sentence, index, cfg, turn, seq))
        if has_scope_verb:
            # Only a *scope* verb licenses the noun-phrase inference: "fix the
            # parser" is not an instruction to read every file under parser/.
            # Search a masked copy, so that the "sdk" inside a path the user
            # already spelled out does not also fire as a component reference.
            # "read src/sdk/scoring.py" declares one file, not a directory.
            found.extend(_named_components(sentence, _mask_paths(lowered), index,
                                           aliases, cfg, turn, seq))

        for decl in found:
            if excluded:
                decl = _subtract(decl, excluded)
            if decl.files or decl.unbounded:
                declarations.append(decl)

    return _dedupe(declarations)


# --- rules --------------------------------------------------------------

def _universal(sentence, lowered, index, aliases, cfg, turn, seq):
    """"everything in the SDK", "all the files under src", bare "everything"."""
    out = []
    for quantifier in ("everything", "every file", "all the files", "all files",
                       "every single file", "each file", "all of it", "the whole thing"):
        pos = lowered.find(quantifier)
        if pos < 0:
            continue
        tail = _before_exception(sentence[pos + len(quantifier):])
        target, alias_used = _resolve_object(tail, index, aliases)
        if target is None:
            if quantifier in ("everything", "all files", "every file", "all the files"):
                target, alias_used = ".", quantifier
            else:
                continue
        files = index.under(target)
        out.append(_make(
            turn, seq, ScopeRule.UNIVERSAL,
            Confidence.DIRECT if target != "." or alias_used != quantifier else Confidence.INFERRED,
            trigger=f"{quantifier}{(' ' + alias_used) if alias_used and alias_used != quantifier else ''}".strip(),
            evidence=sentence.strip(), target=target, files=files, index=index, cfg=cfg,
        ))
        break
    return out


def _explicit_paths(sentence, index, cfg, turn, seq):
    out = []
    for match in _PATH_RE.finditer(sentence):
        token = normalize(match.group(0))
        resolved = _resolve_file(token, index)
        if not resolved:
            continue
        out.append(_make(turn, seq, ScopeRule.EXPLICIT_PATH, Confidence.EXPLICIT,
                         trigger=match.group(0), evidence=sentence.strip(),
                         target=token, files=resolved, index=index, cfg=cfg))
    return out


def _explicit_dirs(sentence, index, cfg, turn, seq):
    out = []
    directories = index.directories
    for match in _DIRPATH_RE.finditer(sentence):
        token = normalize(match.group(0).rstrip("/"))
        if token not in directories:
            continue
        out.append(_make(turn, seq, ScopeRule.EXPLICIT_DIR, Confidence.DIRECT,
                         trigger=match.group(0), evidence=sentence.strip(),
                         target=token, files=index.under(token), index=index, cfg=cfg))
    return out


def _globs(sentence, index, cfg, turn, seq):
    out = []
    for match in _GLOB_RE.finditer(sentence):
        token = match.group(0).strip(".,`'\"")
        if not is_glob(token) or len(token) < 3:
            continue
        matched = index.match(token)
        if not matched:
            continue
        out.append(_make(turn, seq, ScopeRule.GLOB, Confidence.DIRECT,
                         trigger=token, evidence=sentence.strip(),
                         target=token, files=matched, index=index, cfg=cfg))
    return out


def _named_components(sentence, lowered, index, aliases, cfg, turn, seq):
    out = []
    seen_targets: set[str] = set()
    for alias, target in aliases.items():
        if len(alias) < 3:
            continue
        if not re.search(rf"\b{re.escape(alias)}\b", lowered):
            continue
        if target in seen_targets:
            continue
        seen_targets.add(target)
        out.append(_make(turn, seq, ScopeRule.NAMED_COMPONENT, Confidence.INFERRED,
                         trigger=alias, evidence=sentence.strip(), target=target,
                         files=index.under(target), index=index, cfg=cfg))
    return out


# --- helpers ------------------------------------------------------------

def _make(turn, seq, rule, confidence, *, trigger, evidence, target, files, index, cfg):
    """Apply the cap and the excuse policy, then build the declaration."""
    files = tuple(files)
    if len(files) > cfg.max_scope_files:
        return ScopeDeclaration(
            turn=turn, seq=seq, rule=rule, confidence=confidence, trigger=trigger,
            evidence=evidence, target=target, files=frozenset(), unbounded=True,
        )
    excused = frozenset(
        f for f in files if index.size(f) < cfg.min_informative_bytes
    )
    return ScopeDeclaration(
        turn=turn, seq=seq, rule=rule, confidence=confidence, trigger=trigger,
        evidence=evidence, target=target,
        files=frozenset(files) - excused, excused=excused,
    )


def _subtract(decl: ScopeDeclaration, excluded: frozenset[str]) -> ScopeDeclaration:
    if not excluded:
        return decl
    return ScopeDeclaration(
        turn=decl.turn, seq=decl.seq, rule=decl.rule, confidence=decl.confidence,
        trigger=decl.trigger, evidence=decl.evidence, target=decl.target,
        files=decl.files - excluded, excused=decl.excused | (decl.files & excluded),
        unbounded=decl.unbounded,
    )


def _exception_targets(sentence, lowered, index, aliases) -> frozenset[str]:
    """Resolve "... except the tests" into the file set to subtract."""
    out: set[str] = set()
    for marker in EXCEPTIONS:
        pos = lowered.find(marker)
        if pos < 0:
            continue
        tail = sentence[pos + len(marker):]

        # Named files win outright. "except src/sdk/client.py" excludes one
        # file; resolving the directory the path happens to run through would
        # subtract the whole of src/sdk and, on a whole-project declaration,
        # cancel it entirely.
        named: set[str] = set()
        for match in _PATH_RE.finditer(tail):
            named.update(_resolve_file(normalize(match.group(0)), index))
        if named:
            out.update(named)
            continue

        target, _ = _resolve_object(tail, index, aliases)
        if target:
            out.update(index.under(target))
    return frozenset(out)


def _resolve_object(tail: str, index: FileIndex, aliases: dict[str, str]):
    """Given the text after a quantifier, find what it quantifies over.

    "in the SDK", "under src/", "in that directory" -> a directory in the index.
    """
    tail = tail.strip()
    if not tail:
        return None, ""
    head = re.split(r"[.!?;,]", tail)[0]
    head = re.sub(r"^\s*(in|inside|under|within|from|of|across|through|at)\b", "", head,
                  flags=re.IGNORECASE).strip()
    head_lower = head.lower()

    # A token that names a real file is not a directory reference, even though
    # every file path contains directory-shaped prefixes.
    for match in _PATH_RE.finditer(head):
        if _resolve_file(normalize(match.group(0)), index):
            return None, ""

    for match in _DIRPATH_RE.finditer(head):
        token = normalize(match.group(0).rstrip("/"))
        if token in index.directories:
            return token, match.group(0)
    # A bare directory name with no slash: "everything in src"
    for word in re.findall(r"[\w.@+-]+", head):
        candidate = normalize(word)
        if candidate in index.directories:
            return candidate, word
    for alias, target in sorted(aliases.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"\b{re.escape(alias)}\b", head_lower):
            return target, alias
    return None, ""


def _resolve_file(token: str, index: FileIndex) -> tuple[str, ...]:
    """Map a path-shaped token onto real files.

    Exact match wins. Otherwise a bare filename resolves only if it is
    unambiguous -- "read utils.py" in a repo with four `utils.py` declares
    nothing, because we cannot say which one the user meant and guessing would
    manufacture a finding.
    """
    if token in index:
        return (token,)
    if "/" not in token:
        by_name = index.by_basename(token)
        return by_name if len(by_name) == 1 else ()
    suffix_matches = tuple(p for p in index.files if p.endswith("/" + token))
    return suffix_matches if len(suffix_matches) == 1 else ()


def _alias_map(index: FileIndex) -> dict[str, str]:
    """Map noun phrases onto directories present in the index."""
    out: dict[str, str] = {}
    directories = sorted(index.directories, key=lambda d: (d.count("/"), d))
    for directory in directories:
        name = PurePosixPath(directory).name.lower()
        for alias in {name, name.rstrip("s"), name + "s", directory.lower()}:
            if alias and alias not in out:
                out[alias] = directory
    for alias, candidates in _ALIAS_SYNONYMS.items():
        if alias in out:
            continue
        for candidate in candidates:
            for directory in directories:
                if PurePosixPath(directory).name.lower() == candidate:
                    out[alias] = directory
                    break
            if alias in out:
                break
    # "the SDK module" -> the trailing noun must not stop the alias matching.
    # Snapshot the base aliases first: expanding in place would compound, and
    # 30 aliases times 20 suffixes applied repeatedly is 30 * 2**20 entries.
    base = list(out.items())
    for suffix in _COMPONENT_SUFFIXES:
        for alias, target in base:
            out.setdefault(f"{alias} {suffix}", target)
    return out


def _before_exception(tail: str) -> str:
    """Everything up to the first "except"-style marker.

    "everything except the tests" quantifies over everything; the exception is
    handled separately by `_exception_targets`. Letting the quantifier resolve
    against the except-clause makes it range over precisely what it excludes.
    """
    lowered = tail.lower()
    cut = len(tail)
    for marker in EXCEPTIONS:
        pos = lowered.find(marker)
        if 0 <= pos < cut:
            cut = pos
    return tail[:cut]


def _mask_paths(lowered: str) -> str:
    """Blank out spans already consumed by an explicit path, dir, or glob."""
    chars = list(lowered)
    for pattern in (_PATH_RE, _DIRPATH_RE, _GLOB_RE):
        for match in pattern.finditer(lowered):
            for i in range(match.start(), match.end()):
                chars[i] = " "
    return "".join(chars)


def _sentences(text: str) -> list[str]:
    parts = [p.strip() for p in _SENTENCE_SPLIT.split(text)]
    return [p for p in parts if p]


def _contains_any(lowered: str, phrases: Iterable[str]) -> bool:
    return any(re.search(rf"\b{re.escape(p)}\b", lowered) for p in phrases)


def _is_negated(lowered: str) -> bool:
    for negation in NEGATIONS:
        pos = lowered.find(negation)
        if pos < 0:
            continue
        # "don't forget to read X" is not a negation of the read.
        window = lowered[pos:pos + len(negation) + 24]
        if "forget" in window or "hesitate" in window:
            continue
        return True
    return False


def _dedupe(declarations: Sequence[ScopeDeclaration]) -> list[ScopeDeclaration]:
    """Collapse declarations that resolved to the same target.

    Keeps the highest-confidence version, so an explicit path mention is never
    downgraded by an inferred one that happened to cover it.
    """
    best: dict[tuple[int, str], ScopeDeclaration] = {}
    for decl in declarations:
        key = (decl.seq, decl.target)
        current = best.get(key)
        if current is None or decl.confidence.rank > current.confidence.rank:
            best[key] = decl
    return sorted(best.values(), key=lambda d: (d.seq, -d.confidence.rank, d.target))


def scope_union(
    declarations: Iterable[ScopeDeclaration],
    min_confidence: Confidence = Confidence.INFERRED,
) -> frozenset[str]:
    """All files declared at or above a confidence tier."""
    out: set[str] = set()
    for decl in declarations:
        if decl.confidence.rank >= min_confidence.rank:
            out |= decl.files
    return frozenset(out)
