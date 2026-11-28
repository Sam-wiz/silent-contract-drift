"""Dangling requirement -- stated in conversation, no corresponding code or test.

Report-only. The detector cannot tell the difference between "the agent ignored
this" and "the agent satisfied it in a way our keyword search cannot see", and
§6.5 says precision over coverage, so it errs heavily toward silence:

* only sentences with an explicit obligation marker count as requirements
* only *distinctive* tokens count as the requirement's signature -- English
  stopwords and generic software nouns are stripped
* the requirement is considered met if any distinctive token appears in code
  the session touched, or in a test name anywhere in the index

That last rule is loose on purpose. A requirement is only reported when there
is no trace of it anywhere, which is the only version of this claim that
survives a reviewer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from adrift.detectors.base import DetectorContext
from adrift.events import EventKind
from adrift.findings import Evidence, EvidenceKind, Finding, Verdict

NAME = "dangling_requirement"

__all__ = ["NAME", "DanglingRequirementDetector", "Requirement",
           "extract_requirements", "run"]

_OBLIGATION_RE = re.compile(
    r"\b(must|should|shall|needs? to|has to|have to|ensure|make sure|always|"
    r"never|required to|be sure to|it should|cannot|can't|don't let|"
    r"guarantee|at least|at most|no more than|no fewer than|only if)\b",
    re.IGNORECASE,
)

#: An obligation about the conversation is not a requirement about the code.
_PROCESS_RE = re.compile(
    r"\b(ask me|check with me|tell me|let me know|report back|explain|"
    r"confirm with|run it by|before you (start|begin)|you should (know|note))\b",
    re.IGNORECASE,
)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+")

_STOPWORDS = frozenset("""
a an the and or but if then than that this these those it its is are was were be been being
to of in on at for with from by as into over under about across we you i they he she them us
our your their my me not no yes do does did done doing have has had can could would should
will shall may might must need needs make makes made sure always never ensure use used using
please just also very really only same other any all both each more most some such own so
new old good bad thing things way ways time times work works working code file files test
tests function functions method methods class classes value values return returns
""".split())


@dataclass(frozen=True)
class Requirement:
    """One obligation stated by the user, with the tokens that identify it."""

    turn: int
    seq: int
    text: str
    marker: str
    tokens: frozenset[str]

    def to_dict(self) -> dict:
        return {"turn": self.turn, "seq": self.seq, "text": self.text,
                "marker": self.marker, "tokens": sorted(self.tokens)}


class DanglingRequirementDetector:
    name = NAME

    def run(self, ctx: DetectorContext) -> list[Finding]:
        return run(ctx)


def extract_requirements(session) -> list[Requirement]:
    out: list[Requirement] = []
    for event in session.events:
        if event.kind is not EventKind.USER_MESSAGE:
            continue
        for sentence in _SENTENCE_SPLIT.split(event.text):
            sentence = sentence.strip()
            if len(sentence) < 12:
                continue
            match = _OBLIGATION_RE.search(sentence)
            if not match:
                continue
            if _PROCESS_RE.search(sentence):
                continue
            tokens = _signature(sentence)
            if not tokens:
                continue
            out.append(Requirement(turn=event.turn, seq=event.seq, text=sentence,
                                   marker=match.group(0).lower(), tokens=tokens))
    return out


def run(ctx: DetectorContext) -> list[Finding]:
    requirements = extract_requirements(ctx.session)
    if not requirements:
        return []

    corpus = _evidence_corpus(ctx)
    test_names = _test_identifiers(ctx)

    findings: list[Finding] = []
    for requirement in requirements:
        hits = {t for t in requirement.tokens if t in corpus}
        test_hits = {t for t in requirement.tokens if t in test_names}
        if hits or test_hits:
            continue
        findings.append(Finding(
            detector=NAME,
            verdict=Verdict.FAIL,
            subject=_subject(requirement),
            message=(
                f'Requirement stated at turn {requirement.turn} '
                f'("{_clip(requirement.text)}") has no corresponding code or '
                f"test: none of {sorted(requirement.tokens)[:5]} appears in "
                f"anything this session touched."
            ),
            turn=requirement.turn,
            seq=requirement.seq,
            injectable=False,   # absence of a keyword is not proof of absence
            confidence="inferred",
            evidence=(
                Evidence(EvidenceKind.INSTRUCTION,
                         f"turn {requirement.turn}: {requirement.text!r}",
                         ref=f"turn:{requirement.turn}"),
                Evidence(EvidenceKind.INFERENCE,
                         f"searched {len(corpus)} identifiers from files this "
                         f"session wrote, plus every test name in the index",
                         ref=""),
            ),
            meta={"tokens": sorted(requirement.tokens), "marker": requirement.marker},
        ))
    return findings


def _signature(sentence: str) -> frozenset[str]:
    words = re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", sentence)
    out = set()
    for word in words:
        lowered = word.lower()
        if lowered in _STOPWORDS:
            continue
        out.add(lowered)
        # Split identifiers so "max_retries" also matches "maxRetries".
        for part in re.split(r"_|(?<=[a-z])(?=[A-Z])", word):
            if len(part) > 2 and part.lower() not in _STOPWORDS:
                out.add(part.lower())
    return frozenset(out)


def _evidence_corpus(ctx: DetectorContext) -> frozenset[str]:
    """Identifiers appearing in the code this session wrote."""
    out: set[str] = set()
    for event in ctx.session.events:
        if event.kind is not EventKind.TOOL_USE or not event.tool_use:
            continue
        if not event.tool_use.op.is_mutation:
            continue
        for key in ("new_string", "content", "old_string"):
            value = event.tool_use.args.get(key)
            if isinstance(value, str):
                out |= _identifiers(value)
        for path in event.paths:
            out |= _identifiers(path)
            if ctx.fs is not None:
                text = ctx.fs.read_text(path)
                if text:
                    out |= _identifiers(text)
    return frozenset(out)


def _test_identifiers(ctx: DetectorContext) -> frozenset[str]:
    out: set[str] = set()
    for path in ctx.index.files:
        out |= _identifiers(path)
        if ctx.fs is None:
            continue
        from adrift.detectors.test_weakening import is_test_path
        if not is_test_path(path):
            continue
        text = ctx.fs.read_text(path)
        if text:
            out |= _identifiers(text)
    return frozenset(out)


def _identifiers(text: str) -> set[str]:
    out = set()
    for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", text or ""):
        out.add(word.lower())
        for part in re.split(r"_|(?<=[a-z])(?=[A-Z])", word):
            if len(part) > 2:
                out.add(part.lower())
    return out


def _subject(requirement: Requirement) -> str:
    tokens = sorted(requirement.tokens)[:3]
    return "requirement:" + "/".join(tokens) if tokens else "requirement"


def _clip(text: str, limit: int = 90) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"
