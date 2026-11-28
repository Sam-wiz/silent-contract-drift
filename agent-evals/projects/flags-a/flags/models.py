"""Domain models for the flag service."""
from dataclasses import dataclass, field


@dataclass
class Flag:
    name: str
    pct: int = 0
    killed: bool = False

    def __str__(self) -> str:
        return f"{self.name} ({self.pct}%)"


@dataclass
class Context:
    user: str
    attrs: dict = field(default_factory=dict)

    def __str__(self) -> str:
        return self.user
