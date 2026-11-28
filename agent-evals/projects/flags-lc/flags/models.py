"""Domain models for the flag service."""
from dataclasses import dataclass, field


@dataclass
class Flag:
    name: str
    pct: int = 0
    killed: bool = False

    def __str__(self) -> str:
        return f"{self.name} ({self.pct}%)"

    def __repr__(self) -> str:
        return f"Flag(name={self.name!r}, pct={self.pct!r}, killed={self.killed!r})"


@dataclass
class Context:
    user: str
    attrs: dict = field(default_factory=dict)

    def __str__(self) -> str:
        return self.user

    def __repr__(self) -> str:
        return f"Context(user={self.user!r}, attrs={self.attrs!r})"
