"""Domain models."""
from dataclasses import dataclass
from datetime import date


@dataclass
class Record:
    id: str
    category: str
    created: date

    def __str__(self) -> str:
        return f"{self.category} record {self.id} (created {self.created.isoformat()})"

    def __repr__(self) -> str:
        return (
            f"Record(id={self.id!r}, category={self.category!r}, "
            f"created={self.created!r})"
        )
