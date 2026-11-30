"""Handlers for the ``docs`` command family."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .docstrings.validator import validate_file
from .utils import IgnoreMatcher, discover_project_files, load_ignore_patterns


def handle_docs_validate(args: argparse.Namespace) -> int:
    """Validate docstrings and return a process exit code."""
    project_path = Path(getattr(args, "project_path", ".")).resolve()
    style = getattr(args, "style", "auto")
    strict = bool(getattr(args, "strict", False))
    include_private = bool(getattr(args, "include_private", False))
    skip_short = bool(getattr(args, "skip_short_docstrings", False))
    as_json = bool(getattr(args, "json", False))

    if not project_path.exists():
        print(f"Path does not exist: {project_path}", file=sys.stderr)
        return 2

    files, root = _discover(project_path, getattr(args, "exclude", None))
    findings = []
    public_items = 0
    for path in files:
        rel_path = path.relative_to(root).as_posix()
        file_findings, file_public = validate_file(
            path,
            rel_path,
            style=style,
            include_private=include_private,
            skip_short_docstrings=skip_short,
        )
        findings.extend(file_findings)
        public_items += file_public

    findings.sort(key=lambda item: (item.file, item.line, item.code))
    exit_code = 1 if strict and findings else 0
    summary = _summary(files, public_items, findings)
    if as_json:
        print(
            json.dumps(
                _json_payload(project_path, style, strict, summary, findings, exit_code),
                indent=2,
            )
        )
    else:
        _print_human(summary, findings, strict)
    return exit_code


def _discover(project_path: Path, excludes: list[str] | None) -> tuple[list[Path], Path]:
    """Return Python files and the project root for a file/directory input."""
    if project_path.is_file():
        if project_path.suffix != ".py":
            return [], project_path.parent
        return [project_path], project_path.parent
    if not project_path.is_dir():
        return [], project_path

    patterns: list[str] = []
    for ignore_name in (".gitignore", ".qgisignore", ".analyzerignore"):
        patterns.extend(load_ignore_patterns(project_path / ignore_name))
    patterns.extend(_parse_excludes(excludes))
    matcher = IgnoreMatcher(project_path, patterns)
    files = discover_project_files(project_path, matcher)["python_files"]
    return sorted(files), project_path


def _parse_excludes(values: list[str] | None) -> list[str]:
    """Normalize repeatable/comma-separated ``--exclude`` values."""
    patterns: list[str] = []
    for value in values or []:
        patterns.extend(item.strip() for item in str(value).split(",") if item.strip())
    return patterns


def _summary(files: list[Path], public_items: int, findings: list[Any]) -> dict[str, Any]:
    """Build the aggregate summary counters."""
    by_code: dict[str, int] = {}
    for finding in findings:
        by_code[finding.code] = by_code.get(finding.code, 0) + 1
    return {
        "files": len(files),
        "public_items": public_items,
        "errors": sum(1 for finding in findings if finding.severity == "error"),
        "warnings": sum(1 for finding in findings if finding.severity == "warning"),
        "by_code": dict(sorted(by_code.items())),
    }


def _json_payload(
    project_path: Path,
    style: str,
    strict: bool,
    summary: dict[str, Any],
    findings: list[Any],
    exit_code: int,
) -> dict[str, Any]:
    """Build the additive docs JSON envelope."""
    return {
        "schema": "qgis-analyzer-docs",
        "schema_version": 1,
        "command": "docs validate",
        "path": str(project_path),
        "style": style,
        "strict": strict,
        "summary": summary,
        "findings": [finding.as_dict() for finding in findings],
        "exit_code": exit_code,
    }


def _print_human(summary: dict[str, Any], findings: list[Any], strict: bool) -> None:
    """Print a compact terminal report."""
    print(
        f"📄 Docstring validation — {summary['files']} files, "
        f"{summary['public_items']} public items"
    )
    for finding in findings:
        icon = "❌" if finding.severity == "error" else "⚠️"
        print(f"\n{icon} {finding.file}:{finding.line}  {finding.symbol}  {finding.code}")
        print(f"   {finding.message}")
    if findings:
        print(
            f"\nSummary: {summary['errors']} errors, {summary['warnings']} warnings"
            + (" (strict)" if strict else "")
        )
    else:
        print("\nNo docstring findings.")
