"""Handlers for the ``docs`` command family."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .docstrings.baseline import filter_baseline, intersection, load_baseline, write_baseline
from .docstrings.validator import validate_file
from .utils import IgnoreMatcher, discover_project_files, load_ignore_patterns, load_profile_config


@dataclass(frozen=True)
class _DocsSettings:
    """Resolved CLI/profile settings for docs validation."""

    style: str
    strict: bool
    include_private: bool
    skip_short_docstrings: bool
    check_types: bool
    check_asserts: bool
    noqa: bool
    auto_regenerate_baseline: bool
    ignore_codes: set[str]
    excludes: list[str]


def handle_docs_validate(args: argparse.Namespace) -> int:
    """Validate docstrings and return a process exit code."""
    project_path = Path(getattr(args, "project_path", ".")).resolve()
    if not project_path.exists():
        print(f"Path does not exist: {project_path}", file=sys.stderr)
        return 2

    root = project_path if project_path.is_dir() else project_path.parent
    config = load_profile_config(root, getattr(args, "profile", None) or "default")
    doc_config = config.get("rules", {}).get("DOCSTRING", {})
    if not isinstance(doc_config, dict):
        doc_config = {}
    settings = _settings(args, doc_config)
    as_json = bool(getattr(args, "json", False))

    files = _discover(project_path, settings.excludes)
    findings, public_items, noqa_ignored = _validate_files(files, root, settings)
    raw_findings = list(findings)
    findings, baseline_ignored, done, code = _apply_baseline(
        args, doc_config, root, raw_findings, settings, as_json
    )
    if done:
        return code

    findings.sort(key=lambda item: (item.file, item.line, item.code))
    exit_code = 1 if settings.strict and findings else 0
    summary = _summary(files, public_items, findings, noqa_ignored, baseline_ignored)
    if as_json:
        print(
            json.dumps(
                _json_payload(
                    project_path, settings.style, settings.strict, summary, findings, exit_code
                ),
                indent=2,
            )
        )
    else:
        _print_human(summary, findings, settings.strict)
    return exit_code


def _settings(args: argparse.Namespace, config: dict[str, Any]) -> _DocsSettings:
    """Resolve CLI values over profile values."""
    return _DocsSettings(
        style=str(_value(args, "style", config, "style", "auto")),
        strict=bool(_value(args, "strict", config, "strict", False)),
        include_private=bool(_value(args, "include_private", config, "include_private", False)),
        skip_short_docstrings=bool(
            _value(args, "skip_short_docstrings", config, "skip_short_docstrings", False)
        ),
        check_types=bool(_value(args, "check_types", config, "check_types", False)),
        check_asserts=bool(_value(args, "check_asserts", config, "check_asserts", True)),
        noqa=bool(_value(args, "noqa", config, "noqa", True)),
        auto_regenerate_baseline=bool(
            _value(args, "auto_regenerate_baseline", config, "auto_regenerate_baseline", True)
        ),
        ignore_codes=_ignore_codes(args, config),
        excludes=_excludes(args, config),
    )


def _ignore_codes(args: argparse.Namespace, config: dict[str, Any]) -> set[str]:
    """Resolve ignored DOCSTRING codes from CLI and profile."""
    codes = set(_parse_csv(getattr(args, "ignore_code", None)))
    codes.update(str(code) for code in config.get("ignore_codes", []))
    return codes


def _excludes(args: argparse.Namespace, config: dict[str, Any]) -> list[str]:
    """Resolve ignore patterns from CLI and profile."""
    patterns = _parse_csv(getattr(args, "exclude", None))
    patterns.extend(str(pattern) for pattern in config.get("ignore_paths", []))
    return patterns


def _validate_files(
    files: list[Path], root: Path, settings: _DocsSettings
) -> tuple[list[Any], int, int]:
    """Validate files and aggregate findings/public-item/noqa counters."""
    findings: list[Any] = []
    public_items = 0
    noqa_ignored = 0
    for path in files:
        file_findings, file_public, file_noqa = validate_file(
            path,
            path.relative_to(root).as_posix(),
            style=settings.style,
            include_private=settings.include_private,
            skip_short_docstrings=settings.skip_short_docstrings,
            check_types=settings.check_types,
            check_asserts=settings.check_asserts,
            noqa=settings.noqa,
            ignore_codes=settings.ignore_codes,
        )
        findings.extend(file_findings)
        public_items += file_public
        noqa_ignored += file_noqa
    findings.sort(key=lambda item: (item.file, item.line, item.code))
    return findings, public_items, noqa_ignored


def _apply_baseline(
    args: argparse.Namespace,
    config: dict[str, Any],
    root: Path,
    findings: list[Any],
    settings: _DocsSettings,
    as_json: bool,
) -> tuple[list[Any], int, bool, int]:
    """Apply generation/filtering and return findings/ignored/done/code."""
    path = _baseline_path(args, config, root)
    if path is None:
        return findings, 0, False, 0
    if getattr(args, "generate_baseline", False):
        try:
            write_baseline(path, findings)
        except OSError as exc:
            print(f"Could not write baseline: {exc}", file=sys.stderr)
            return findings, 0, True, 2
        if not as_json:
            print(f"Baseline written to {path} ({len(findings)} findings).")
            return [], 0, True, 0
        return findings, 0, False, 0
    try:
        baseline = load_baseline(path)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return findings, 0, True, 2
    current, ignored = filter_baseline(findings, baseline)
    if settings.auto_regenerate_baseline:
        try:
            write_baseline(path, _intersection_findings(findings, baseline))
        except OSError as exc:
            print(f"Could not update baseline: {exc}", file=sys.stderr)
            return current, ignored, True, 2
    return current, ignored, False, 0


def _intersection_findings(
    findings: list[Any], baseline: set[tuple[str, str, str, str, str]]
) -> list[Any]:
    """Keep findings whose stable keys are still in the old baseline."""
    keys = intersection(baseline, findings)
    return [finding for finding in findings if finding.baseline_key() in keys]


def _baseline_path(args: argparse.Namespace, config: dict[str, Any], root: Path) -> Path | None:
    """Resolve the optional baseline path."""
    raw = getattr(args, "baseline", None) or config.get("baseline")
    if not raw:
        return None
    path = Path(str(raw))
    return path if path.is_absolute() else root / path


def _value(
    args: argparse.Namespace, attr: str, config: dict[str, Any], key: str, default: Any
) -> Any:
    """Resolve CLI > profile > default."""
    cli_value = getattr(args, attr, None)
    if cli_value is not None:
        return cli_value
    return config.get(key, default)


def _discover(project_path: Path, excludes: list[str]) -> list[Path]:
    """Return Python files for a file/directory input."""
    if project_path.is_file():
        return [project_path] if project_path.suffix == ".py" else []
    patterns: list[str] = []
    for ignore_name in (".gitignore", ".qgisignore", ".analyzerignore"):
        patterns.extend(load_ignore_patterns(project_path / ignore_name))
    patterns.extend(excludes)
    matcher = IgnoreMatcher(project_path, patterns)
    files = discover_project_files(project_path, matcher)["python_files"]
    return sorted(files)


def _parse_csv(values: list[str] | None) -> list[str]:
    """Normalize repeatable/comma-separated values."""
    result: list[str] = []
    for value in values or []:
        result.extend(item.strip() for item in str(value).split(",") if item.strip())
    return result


def _summary(
    files: list[Path],
    public_items: int,
    findings: list[Any],
    noqa_ignored: int = 0,
    baseline_ignored: int = 0,
) -> dict[str, Any]:
    """Build aggregate counters."""
    by_code: dict[str, int] = {}
    for finding in findings:
        by_code[finding.code] = by_code.get(finding.code, 0) + 1
    return {
        "files": len(files),
        "public_items": public_items,
        "errors": sum(1 for finding in findings if finding.severity == "error"),
        "warnings": sum(1 for finding in findings if finding.severity == "warning"),
        "by_code": dict(sorted(by_code.items())),
        "noqa_ignored": noqa_ignored,
        "baseline_ignored": baseline_ignored,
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
