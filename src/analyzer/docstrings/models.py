"""Data models for docstring validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DocstringSection:
    """One parsed docstring section.

    Args:
        kind: Normalized section kind (``args``, ``returns``, ``yields`` or
            ``raises``).
        entries: Mapping of documented name to its description/type.
        line: One-based line within the docstring.
    """

    kind: str
    entries: dict[str, str] = field(default_factory=dict)
    line: int = 0


@dataclass(frozen=True)
class DocstringDocument:
    """A parsed docstring.

    Args:
        style: ``google``, ``numpy``, ``sphinx`` or ``unknown``.
        summary: Short summary before the first section.
        sections: Parsed sections in source order.
    """

    style: str
    summary: str
    sections: list[DocstringSection] = field(default_factory=list)


@dataclass(frozen=True)
class DocstringFinding:
    """One structural docstring finding.

    Args:
        file: Project-relative file path.
        line: Source line of the function/class.
        symbol: Qualified symbol name.
        code: Stable ``DOCSTRING_*`` code.
        severity: ``error`` or ``warning``.
        message: Human-readable explanation.
        section: Related docstring section, if any.
        expected: Expected name/type, if applicable.
        found: Found name/type, if applicable.
    """

    file: str
    line: int
    symbol: str
    code: str
    severity: str
    message: str
    section: str | None = None
    expected: str | None = None
    found: str | None = None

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
