"""adrift — agent session drift detection.

Watches a coding-agent session against its own history and the filesystem, and
intervenes rather than reports.

Local-only, permanently. There is no network client anywhere in this package,
no account, and nothing that phones home (Project Context.md §6.1). Provable
privacy is both a real position and the precondition for pointing this at
private code.

Two layers:

* `adrift.detectors` -- Layer 1, mechanical. Deterministic, no model in the
  loop, no false-positive surface worth switching off. Ships first.
* `adrift.probes`   -- Layer 2, paired probes. Off by default; held back until
  Layer 1 has earned trust.

And `adrift.experiments`, which is the part that decides whether either layer
deserves to exist.
"""

from adrift.config import Config
from adrift.events import (
    SCHEMA_VERSION,
    Event,
    EventKind,
    FileOp,
    Session,
    ToolResult,
    ToolUse,
)
from adrift.findings import Evidence, EvidenceKind, Finding, FindingSet, Verdict

__version__ = "0.1.0"

__all__ = [
    "Config",
    "Event",
    "EventKind",
    "Evidence",
    "EvidenceKind",
    "FileOp",
    "Finding",
    "FindingSet",
    "SCHEMA_VERSION",
    "Session",
    "ToolResult",
    "ToolUse",
    "Verdict",
    "__version__",
]
