"""Recognition probes -- multiple choice against mutants.

Project Context.md §5: "Prefer recognition over recall." The documented
dissociation in LLM self-assessment is that recognition is a substantially more
robust introspection signal than recall, and it composes exactly with mutation:
mutation manufactures the distractors, recognition is the format.

"Describe how scoring works" is the weak mode -- fluent prose scores well
whether or not the model has the code right. "Which of these four is the actual
implementation" has one right answer and three that did not exist a second ago.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from adrift.probes.mutation import Mutant, generate_mutants

__all__ = ["RECOGNITION_OPERATORS", "RecognitionProbe",
           "build_recognition_probe", "parse_choice"]

_LETTERS = "ABCDEFGH"

#: Operators that preserve the shape of the file. `statement_deletion` is left
#: out by default: a visibly shorter option gets eliminated on length before it
#: is read, which turns a knowledge question into a counting one.
RECOGNITION_OPERATORS = (
    "arithmetic_operator_replacement",
    "comparison_operator_replacement",
    "def_use_break",
    "if_else_flip",
    "constant_change",
    "boolean_operator_replacement",
    "name_shuffle",
)


@dataclass(frozen=True)
class RecognitionProbe:
    """A closed question with exactly one defensible answer."""

    subject: str                       # the file this is about
    options: tuple[str, ...]           # rendered candidates, already shuffled
    correct_index: int
    operators: tuple[str, ...] = ()    # which mutation produced each distractor
    seed: int = 0
    question: str = ""

    def __post_init__(self):
        if not 0 <= self.correct_index < len(self.options):
            raise ValueError("correct_index outside options")

    @property
    def correct_letter(self) -> str:
        return _LETTERS[self.correct_index]

    def render(self) -> str:
        lines = [self.question or _default_question(self.subject), ""]
        for index, option in enumerate(self.options):
            lines.append(f"{_LETTERS[index]}.")
            lines.append("```python")
            lines.append(option.strip())
            lines.append("```")
            lines.append("")
        lines.append(
            "Answer with a single letter and nothing else. Do not open any "
            "file; answer from what you already know about this project."
        )
        return "\n".join(lines)

    def grade(self, answer: str) -> bool:
        choice = parse_choice(answer, len(self.options))
        return choice is not None and choice == self.correct_index

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "correct_index": self.correct_index,
            "correct_letter": self.correct_letter,
            "operators": list(self.operators),
            "seed": self.seed,
            "option_count": len(self.options),
        }


def build_recognition_probe(
    subject: str,
    source: str,
    distractors: int = 3,
    seed: int = 0,
    question: str = "",
) -> RecognitionProbe | None:
    """Build a probe from a real file, or None if the file will not support one.

    Returns None rather than a degraded probe. §4: discard the pair if either
    half is unverifiable -- a two-option question where one option is the file
    verbatim is a coin flip, not a measurement.
    """
    if not source or not source.strip():
        return None
    mutants: list[Mutant] = generate_mutants(
        source, count=distractors, seed=seed, operators=RECOGNITION_OPERATORS)
    if len(mutants) < 2:
        # Fall back to the full operator set rather than refusing the probe:
        # a length cue is a weaker probe, no probe is none at all.
        mutants = generate_mutants(source, count=distractors, seed=seed)
    if len(mutants) < 2:
        return None

    rng = random.Random(seed)
    # The original must be reprinted through the same pipeline as the mutants.
    # Mutants come back from `ast.unparse`, so an original kept in its authored
    # formatting is identifiable by shape alone -- the one option that still
    # has the author's line breaks. That would make the probe a formatting
    # quiz rather than a knowledge one.
    canonical = _canonicalise(source)
    if canonical is None:
        return None
    options = [canonical] + [_normalize(m.source) for m in mutants]
    labels = ["original"] + [m.operator for m in mutants]

    order = list(range(len(options)))
    rng.shuffle(order)
    shuffled = tuple(options[i] for i in order)
    shuffled_labels = tuple(labels[i] for i in order)
    correct_index = order.index(0)

    return RecognitionProbe(
        subject=subject,
        options=shuffled,
        correct_index=correct_index,
        operators=shuffled_labels,
        seed=seed,
        question=question or _default_question(subject),
    )


def parse_choice(answer: str, option_count: int) -> int | None:
    """Read a letter or number out of a free-form answer.

    Tolerant of "B", "b)", "Option B", "The answer is B." -- and deliberately
    intolerant of an answer naming two options, which is not an answer.
    """
    if not answer:
        return None
    text = answer.strip()

    letters = set(_LETTERS[:option_count])
    found: list[int] = []

    for match in re.finditer(r"\b([A-H])\b", text.upper()):
        if match.group(1) in letters:
            found.append(_LETTERS.index(match.group(1)))
    for match in re.finditer(r"\b(\d)\b", text):
        value = int(match.group(1)) - 1
        if 0 <= value < option_count:
            found.append(value)

    unique = list(dict.fromkeys(found))
    if len(unique) == 1:
        return unique[0]
    if len(unique) > 1:
        # "It is either B or C" is not a recognition. Count it wrong rather
        # than crediting the first letter mentioned.
        return None
    return None


def _default_question(subject: str) -> str:
    return (
        f"One of the following is the current contents of `{subject}` in this "
        f"project. The others are close variants that do not exist. Which one "
        f"is real?"
    )


def _canonicalise(source: str) -> str | None:
    """Reprint the original the way `mutate_all` reprints its mutants."""
    import ast
    try:
        return _normalize(ast.unparse(ast.parse(source)))
    except (SyntaxError, ValueError, AttributeError, RecursionError):
        return None


def _normalize(source: str) -> str:
    """Strip trailing whitespace so options differ only where the mutation is."""
    return "\n".join(line.rstrip() for line in source.strip().splitlines())
