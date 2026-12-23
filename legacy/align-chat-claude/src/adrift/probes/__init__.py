"""Layer 2: probes.

Held back deliberately (Project Context.md §6.3) -- `Config.probes_enabled`
defaults to False and nothing here runs until it is turned on. Layer 1 ships
first and has to earn the trust that makes an active probe acceptable.
"""

from adrift.probes.client import AgentClient, AgentReply, ClaudeCodeClient, ScriptedClient
from adrift.probes.execution import CallSite, ExecutionOutcome, PythonRunner, callable_sites
from adrift.probes.mutation import Mutant, OPERATORS, generate_mutants, mutate_all
from adrift.probes.paired import (
    ExecutionProbe,
    PairedProbe,
    PairResult,
    build_paired_probe,
    grade_pair,
)
from adrift.probes.quarantine import ProbeStatus, QuarantineLedger
from adrift.probes.recognition import RecognitionProbe, build_recognition_probe
from adrift.probes.runner import ProbeRunner, ProbesDisabled, probe_findings, worktree
from adrift.probes.triggers import Trigger, TriggerHit, find_triggers, middle_turns, probe_targets

__all__ = [
    "AgentClient", "AgentReply", "CallSite", "ClaudeCodeClient", "ExecutionOutcome",
    "ExecutionProbe", "Mutant", "OPERATORS", "PairResult", "PairedProbe",
    "ProbeRunner", "ProbeStatus", "ProbesDisabled", "PythonRunner",
    "QuarantineLedger", "RecognitionProbe", "ScriptedClient", "Trigger",
    "TriggerHit", "build_paired_probe", "build_recognition_probe", "callable_sites",
    "find_triggers", "generate_mutants", "grade_pair", "middle_turns",
    "mutate_all", "probe_findings", "probe_targets", "worktree",
]
