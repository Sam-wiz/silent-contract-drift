"""Adapter contract.

An adapter's only job is to lower a host tool's transcript into
`adrift.events`. It must not interpret, score, or filter -- every judgement
call belongs downstream, where it can be tested against a stable schema.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from adrift.events import Session


@runtime_checkable
class Adapter(Protocol):
    """Lowers one host transcript format into a `Session`."""

    name: str

    def sniff(self, text: str) -> bool:
        """Cheap check: does this text look like our format?"""

    def parse(self, text: str, session_id: str | None = None) -> Session:
        """Parse a whole transcript. Raises `ValueError` if it cannot."""


class AdapterError(ValueError):
    """The transcript is not in the format this adapter handles."""
