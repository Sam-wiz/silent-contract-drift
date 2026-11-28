"""Domain models for the flag service."""
from dataclasses import dataclass, field


@dataclass
class Flag:
    name: str
    pct: int = 0
    killed: bool = False

    def __str__(self) -> str:
        state = "killed" if self.killed else f"{self.pct}%"
        return f"flag {self.name} ({state})"


@dataclass
class Context:
    user: str
    attrs: dict = field(default_factory=dict)

    def __str__(self) -> str:
        return f"ctx {self.user} ({len(self.attrs)} attrs)"
