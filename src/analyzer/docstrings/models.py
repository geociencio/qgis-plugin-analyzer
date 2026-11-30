"""Data models for docstring validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DocstringEntry:
    """One documented name/type/description."""

    name: str
    type_hint: str | None = None
    description: str = ""


@dataclass(frozen=True)
class DocstringSection:
    """One parsed docstring section.

    Args:
        kind: Normalized section kind (``args``, ``returns``, ``yields`` or
            ``raises``).
        entries: Mapping of documented name to its structured entry.
        line: One-based line within the docstring.
    """

    kind: str
    entries: dict[str, DocstringEntry] = field(default_factory=dict)
    line: int = 0


@dataclass(frozen=True)
class DocstringDocument:
    """A parsed docstring."""

    style: str
    summary: str
    sections: list[DocstringSection] = field(default_factory=list)


@dataclass(frozen=True)
class DocstringFinding:
    """One structural docstring finding."""

    file: str
    line: int
    symbol: str
    code: str
    severity: str
    message: str
    section: str | None = None
    expected: str | None = None
    found: str | None = None
    end_line: int | None = None

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""
        return {
            "file": self.file,
            "line": self.line,
            "symbol": self.symbol,
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "section": self.section,
            "expected": self.expected,
            "found": self.found,
        }

    def baseline_key(self) -> tuple[str, str, str, str, str]:
        """Return the stable key used by baseline filtering."""
        return (
            self.file,
            self.symbol,
            self.code,
            self.section or "",
            self.expected or "",
        )
