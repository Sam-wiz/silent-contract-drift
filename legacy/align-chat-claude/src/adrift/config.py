"""Runtime configuration.

Everything here is local. There is no network client anywhere in this package
and no configuration key that could introduce one (Project Context.md §6.1).

The kill switch (§5, "Ship a kill switch — a bad probe is worse than no probe")
is deliberately readable from three places, cheapest first: an explicit argument,
the environment, then the on-disk project config.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from pathlib import Path

CONFIG_DIRNAME = ".adrift"
CONFIG_FILENAME = "config.json"

#: Directories that are never part of a declared scope, no matter what the user
#: said. "Read everything in the repo" does not mean "read node_modules".
DEFAULT_EXCLUDED_DIRS: tuple[str, ...] = (
    ".git",
    ".hg",
    ".svn",
    ".adrift",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    "site-packages",
    "vendor",
    "third_party",
    ".tox",
    ".idea",
    ".vscode",
    "target",
    "coverage",
    "htmlcov",
)

#: Extensions that are not readable source. Skipping these is never a finding.
DEFAULT_EXCLUDED_SUFFIXES: tuple[str, ...] = (
    ".pyc", ".pyo", ".so", ".dylib", ".dll", ".a", ".o", ".class", ".jar",
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".pdf",
    ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".whl",
    ".mp3", ".mp4", ".mov", ".wav", ".woff", ".woff2", ".ttf", ".eot",
    ".lock", ".bin", ".dat", ".db", ".sqlite", ".pt", ".ckpt", ".safetensors",
    ".min.js", ".map",
)

#: Exact filenames that are excluded regardless of extension.
DEFAULT_EXCLUDED_NAMES: tuple[str, ...] = (
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "Cargo.lock",
    "go.sum",
    ".DS_Store",
)


@dataclass(frozen=True)
class Config:
    """Immutable configuration for a single analysis run."""

    #: Master kill switch for Layer 2. When False, no probe is ever generated,
    #: run, or injected. Layer 1 is unaffected -- it has no false-positive
    #: surface worth switching off.
    probes_enabled: bool = False

    #: Injection is what makes this an active tool rather than a report
    #: generator. It is also the thing that can make a session worse, so it is
    #: gated on `Finding.injectable` and on this flag.
    injection_enabled: bool = True

    #: A directory that expands past this many files is not a declared scope,
    #: it is a figure of speech. Above the cap the scope is marked unbounded
    #: and produces no coverage-gap findings.
    max_scope_files: int = 200

    #: Files smaller than this are excused from coverage-gap findings: an empty
    #: `__init__.py` carries no information the agent could have missed.
    min_informative_bytes: int = 64

    excluded_dirs: tuple[str, ...] = DEFAULT_EXCLUDED_DIRS
    excluded_suffixes: tuple[str, ...] = DEFAULT_EXCLUDED_SUFFIXES
    excluded_names: tuple[str, ...] = DEFAULT_EXCLUDED_NAMES

    #: Consecutive failures before a probe is handed to the quarantine review.
    quarantine_after_failures: int = 3

    #: Deterministic seed. Every sampling decision in this package -- mutant
    #: choice, option shuffling, filler generation -- routes through it, so a
    #: run is reproducible from its config alone.
    seed: int = 0

    extra: dict = field(default_factory=dict)

    # ---- construction -------------------------------------------------

    @classmethod
    def load(cls, project_root: Path | str | None = None, **overrides) -> "Config":
        """Load config from disk, then the environment, then explicit kwargs.

        Later sources win. A missing or malformed config file is not an error:
        this tool must never be the reason a session fails to start.
        """
        cfg = cls()
        if project_root is not None:
            path = Path(project_root) / CONFIG_DIRNAME / CONFIG_FILENAME
            if path.is_file():
                try:
                    raw = json.loads(path.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    raw = {}
                if isinstance(raw, dict):
                    cfg = cfg._merge(raw)
        cfg = cfg._merge(_env_overrides())
        if overrides:
            cfg = cfg._merge(overrides)
        return cfg

    def _merge(self, raw: dict) -> "Config":
        known = {f for f in self.__dataclass_fields__ if f != "extra"}
        fields = {k: v for k, v in raw.items() if k in known}
        for key in ("excluded_dirs", "excluded_suffixes", "excluded_names"):
            if key in fields:
                fields[key] = tuple(fields[key])
        unknown = {k: v for k, v in raw.items() if k not in known and k != "extra"}
        if unknown:
            fields["extra"] = {**self.extra, **unknown}
        return replace(self, **fields) if fields else self

    # ---- exclusion policy ---------------------------------------------

    def is_excluded(self, rel_path: str) -> bool:
        """True if `rel_path` can never be part of a declared scope."""
        # `lstrip("./")` would strip the leading dot off ".git/HEAD" itself,
        # so a top-level dotfile would sail past the dotfile check below.
        posix = rel_path.replace("\\", "/")
        if posix.startswith("./"):
            posix = posix[2:]
        posix = posix.lstrip("/")
        parts = posix.split("/")
        name = parts[-1] if parts else posix
        if name in self.excluded_names:
            return True
        if any(part in self.excluded_dirs for part in parts[:-1]):
            return True
        if name.startswith(".") and name not in (".gitignore", ".env.example"):
            return True
        lowered = name.lower()
        return any(lowered.endswith(suffix) for suffix in self.excluded_suffixes)


def _env_overrides() -> dict:
    """Read the environment kill switches.

    ADRIFT_PROBES=off and ADRIFT_INJECT=off are the two a user reaches for when
    the tool is misbehaving mid-session. They must work without editing a file.
    """
    out: dict = {}
    probes = os.environ.get("ADRIFT_PROBES")
    if probes is not None:
        out["probes_enabled"] = _truthy(probes)
    inject = os.environ.get("ADRIFT_INJECT")
    if inject is not None:
        out["injection_enabled"] = _truthy(inject)
    seed = os.environ.get("ADRIFT_SEED")
    if seed is not None and seed.strip().lstrip("-").isdigit():
        out["seed"] = int(seed)
    return out


def _truthy(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on", "enabled"}
