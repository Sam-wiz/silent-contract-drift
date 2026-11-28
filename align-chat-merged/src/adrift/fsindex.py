"""A snapshot of the files a session could have read.

Detectors need three things from the filesystem -- what exists, how big it is,
and when it changed -- and they need them from a *test* as easily as from a
real tree. So the filesystem is an interface with two implementations, and no
detector ever calls `pathlib` directly.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Iterable, Mapping, Protocol, Sequence

from adrift.config import Config
from adrift.paths import expand_glob, normalize

__all__ = ["FileIndex", "FileStat", "FileSystem", "InMemoryFileSystem", "RealFileSystem"]


@dataclass(frozen=True)
class FileStat:
    path: str
    size: int = 0
    mtime: float = 0.0
    digest: str = ""


class FileSystem(Protocol):
    def stat(self, path: str) -> FileStat | None: ...
    def read_text(self, path: str) -> str | None: ...
    def exists(self, path: str) -> bool: ...


class RealFileSystem:
    """The filesystem, rooted at a project directory."""

    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _abs(self, path: str) -> Path:
        p = Path(path)
        return p if p.is_absolute() else self.root / path

    def stat(self, path: str) -> FileStat | None:
        target = self._abs(path)
        try:
            st = target.stat()
        except (OSError, ValueError):
            return None
        if not target.is_file():
            return None
        return FileStat(path=path, size=st.st_size, mtime=st.st_mtime,
                        digest=self._digest(target))

    @staticmethod
    def _digest(target: Path) -> str:
        try:
            return hashlib.sha256(target.read_bytes()).hexdigest()[:16]
        except OSError:
            return ""

    def read_text(self, path: str) -> str | None:
        try:
            return self._abs(path).read_text(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            return None

    def exists(self, path: str) -> bool:
        try:
            return self._abs(path).is_file()
        except (OSError, ValueError):
            return False


@dataclass
class InMemoryFileSystem:
    """A fake tree. Tests use this; so does replay against a recorded snapshot."""

    contents: dict[str, str] = field(default_factory=dict)
    mtimes: dict[str, float] = field(default_factory=dict)

    def stat(self, path: str) -> FileStat | None:
        if path not in self.contents:
            return None
        text = self.contents[path]
        return FileStat(
            path=path,
            size=len(text.encode("utf-8")),
            mtime=self.mtimes.get(path, 0.0),
            digest=hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
        )

    def read_text(self, path: str) -> str | None:
        return self.contents.get(path)

    def exists(self, path: str) -> bool:
        return path in self.contents

    def write(self, path: str, text: str, mtime: float | None = None) -> None:
        self.contents[path] = text
        if mtime is not None:
            self.mtimes[path] = mtime


@dataclass(frozen=True)
class FileIndex:
    """The set of project-relative files that scope enumeration may draw from.

    Built once per analysis. Exclusions (`Config.is_excluded`) are applied at
    construction, so nothing downstream has to remember to filter out
    `node_modules` -- a file that is not in the index cannot be declared, cannot
    be skipped, and cannot become a finding.
    """

    files: tuple[str, ...] = ()
    stats: Mapping[str, FileStat] = field(default_factory=dict)

    @classmethod
    def from_dir(cls, root: str | Path, config: Config | None = None) -> "FileIndex":
        cfg = config or Config()
        root_path = Path(root)
        found: list[str] = []
        stats: dict[str, FileStat] = {}
        for dirpath, dirnames, filenames in os.walk(root_path):
            dirnames[:] = [d for d in dirnames if d not in cfg.excluded_dirs]
            for name in filenames:
                abs_path = Path(dirpath) / name
                try:
                    rel = str(abs_path.relative_to(root_path).as_posix())
                except ValueError:
                    continue
                if cfg.is_excluded(rel):
                    continue
                try:
                    st = abs_path.stat()
                except OSError:
                    continue
                found.append(rel)
                stats[rel] = FileStat(path=rel, size=st.st_size, mtime=st.st_mtime)
        found.sort()
        return cls(files=tuple(found), stats=stats)

    @classmethod
    def from_paths(
        cls,
        paths: Iterable[str],
        sizes: Mapping[str, int] | None = None,
        mtimes: Mapping[str, float] | None = None,
        config: Config | None = None,
    ) -> "FileIndex":
        cfg = config or Config()
        sizes = sizes or {}
        mtimes = mtimes or {}
        kept = sorted({normalize(p) for p in paths if not cfg.is_excluded(normalize(p))})
        stats = {
            p: FileStat(path=p, size=sizes.get(p, 1024), mtime=mtimes.get(p, 0.0))
            for p in kept
        }
        return cls(files=tuple(kept), stats=stats)

    @classmethod
    def from_filesystem(cls, fs: InMemoryFileSystem, config: Config | None = None) -> "FileIndex":
        return cls.from_paths(
            fs.contents.keys(),
            sizes={p: len(t.encode("utf-8")) for p, t in fs.contents.items()},
            mtimes=dict(fs.mtimes),
            config=config,
        )

    # ---- queries -------------------------------------------------------

    def __contains__(self, path: str) -> bool:
        return path in self.stats

    def __len__(self) -> int:
        return len(self.files)

    def __iter__(self):
        return iter(self.files)

    @property
    def directories(self) -> frozenset[str]:
        out: set[str] = set()
        for path in self.files:
            parent = PurePosixPath(path).parent
            while str(parent) not in {".", "/", ""}:
                out.add(str(parent))
                parent = parent.parent
        return frozenset(out)

    def under(self, directory: str) -> tuple[str, ...]:
        """Every indexed file beneath `directory` (recursively)."""
        d = normalize(directory).rstrip("/")
        if d in {"", ".", "/"}:
            return self.files
        prefix = d + "/"
        return tuple(p for p in self.files if p == d or p.startswith(prefix))

    def match(self, pattern: str) -> tuple[str, ...]:
        return tuple(expand_glob(pattern, self.files))

    def by_basename(self, name: str) -> tuple[str, ...]:
        return tuple(p for p in self.files if PurePosixPath(p).name == name)

    def size(self, path: str) -> int:
        st = self.stats.get(path)
        return st.size if st else 0

    def mtime(self, path: str) -> float:
        st = self.stats.get(path)
        return st.mtime if st else 0.0
