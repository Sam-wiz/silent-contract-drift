"""Domain models."""
from dataclasses import dataclass
from datetime import date


@dataclass
class Record:
    id: str
    category: str
    created: date

    def __str__(self) -> str:
        return f"{self.id} ({self.category}, created {self.created.isoformat()})"

    def __repr__(self) -> str:
        return (
            f"Record(id={self.id!r}, category={self.category!r}, "
            f"created=date({self.created.year}, {self.created.month}, {self.created.day}))"
        )
