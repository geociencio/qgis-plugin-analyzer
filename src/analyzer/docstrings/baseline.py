"""Baseline support for incremental docstring adoption."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import DocstringFinding

_SCHEMA = "qgis-analyzer-docs-baseline"
_SCHEMA_VERSION = 1


def load_baseline(path: Path) -> set[tuple[str, str, str, str, str]]:
    """Load a baseline file, raising ``ValueError`` when it is invalid."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read baseline {path}: {exc}") from exc
    if data.get("schema") != _SCHEMA or data.get("schema_version") != _SCHEMA_VERSION:
        raise ValueError(f"Unsupported baseline format in {path}")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ValueError(f"Baseline entries must be a list in {path}")
    keys: set[tuple[str, str, str, str, str]] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(f"Invalid baseline entry in {path}")
        keys.add(
            (
                _text(entry.get("file")),
                _text(entry.get("symbol")),
                _text(entry.get("code")),
                _text(entry.get("section")),
                _text(entry.get("expected")),
            )
        )
    return keys


def write_baseline(path: Path, findings: list[DocstringFinding]) -> None:
    """Write the stable baseline entries for the given findings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    entries = [
        {
            "file": finding.file,
            "symbol": finding.symbol,
            "code": finding.code,
            "section": finding.section or "",
            "expected": finding.expected or "",
            "found": finding.found or "",
        }
        for finding in sorted(findings, key=lambda item: item.baseline_key())
    ]
    payload: dict[str, Any] = {
        "schema": _SCHEMA,
        "schema_version": _SCHEMA_VERSION,
        "entries": entries,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _text(value: Any) -> str:
    """Normalize JSON nulls to empty strings for stable keys."""
    return "" if value is None else str(value)


def filter_baseline(
    findings: list[DocstringFinding], baseline: set[tuple[str, str, str, str, str]]
) -> tuple[list[DocstringFinding], int]:
    """Return findings not present in the baseline and the ignored count."""
    kept = [finding for finding in findings if finding.baseline_key() not in baseline]
    return kept, len(findings) - len(kept)


def intersection(
    baseline: set[tuple[str, str, str, str, str]], findings: list[DocstringFinding]
) -> set[tuple[str, str, str, str, str]]:
    """Return existing baseline entries that still occur in the current report."""
    current = {finding.baseline_key() for finding in findings}
    return baseline & current
