"""Domain models for the document IR."""
from dataclasses import dataclass, field


@dataclass
class Block:
    kind: str            # front_matter | title | abstract | body | appendix | heading
    text: str = ""
    meta: dict = field(default_factory=dict)

    def __str__(self):
        return f"{self.kind}: {self.text}" if self.text else self.kind


@dataclass
class Document:
    blocks: list = field(default_factory=list)

    def kinds(self):
        return [b.kind for b in self.blocks]

    def __str__(self):
        return f"Document[{', '.join(self.kinds())}]"
