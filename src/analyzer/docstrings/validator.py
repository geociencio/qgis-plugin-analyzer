"""Validate docstring sections against function signatures and bodies."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from .models import DocstringDocument, DocstringEntry, DocstringFinding
from .parser import detect_style, parse_docstring

_HELPERS = {"self", "cls"}
_NOQA_RE = re.compile(r"#\s*noqa(?::\s*([A-Za-z0-9_, ]+))?", re.IGNORECASE)
_TYPE_ALIASES = {
    "List": "list",
    "Dict": "dict",
    "Tuple": "tuple",
    "Set": "set",
    "FrozenSet": "frozenset",
}


def validate_file(
    path: Path,
    rel_path: str,
    *,
    style: str = "auto",
    include_private: bool = False,
    skip_short_docstrings: bool = False,
    check_types: bool = False,
    check_asserts: bool = True,
    noqa: bool = True,
    ignore_codes: set[str] | None = None,
) -> tuple[list[DocstringFinding], int, int]:
    """Validate one Python file and return ``(findings, public_items, noqa)``."""
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except (OSError, SyntaxError) as exc:
        line = getattr(exc, "lineno", 1) or 1
        return (
            [
                DocstringFinding(
                    file=rel_path,
                    line=line,
                    symbol="<module>",
                    code="DOCSTRING_SYNTAX_ERROR",
                    severity="error",
                    message=f"Could not parse file: {exc}",
                )
            ],
            0,
            0,
        )
    return validate_tree(
        tree,
        rel_path,
        style=style,
        include_private=include_private,
        skip_short_docstrings=skip_short_docstrings,
        check_types=check_types,
        check_asserts=check_asserts,
        noqa=noqa,
        ignore_codes=ignore_codes,
        source=source,
    )


def validate_tree(
    tree: ast.Module,
    file: str,
    *,
    style: str = "auto",
    include_private: bool = False,
    skip_short_docstrings: bool = False,
    check_types: bool = False,
    check_asserts: bool = True,
    noqa: bool = True,
    ignore_codes: set[str] | None = None,
    source: str | None = None,
) -> tuple[list[DocstringFinding], int, int]:
    """Validate all public functions/classes in an AST."""
    findings: list[DocstringFinding] = []
    public_items = 1
    module_doc = ast.get_docstring(tree)
    if not module_doc:
        findings.append(
            DocstringFinding(
                file=file,
                line=1,
                symbol="<module>",
                code="DOCSTRING_MISSING",
                severity="warning",
                message="Module is missing a docstring.",
            )
        )

    for node, symbol in _iter_symbols(tree):
        if isinstance(node, ast.ClassDef):
            if not _is_public(node.name, include_private):
                continue
            public_items += 1
            if not ast.get_docstring(node):
                findings.append(_missing(file, node, symbol))
            continue
        if not _is_public(node.name, include_private) or _is_overload(node):
            continue
        public_items += 1
        findings.extend(
            _validate_function(
                node,
                file,
                symbol,
                style=style,
                skip_short_docstrings=skip_short_docstrings,
                check_types=check_types,
                check_asserts=check_asserts,
            )
        )
    if ignore_codes:
        findings = [finding for finding in findings if finding.code not in ignore_codes]
    if noqa and source is not None:
        findings, noqa_count = _filter_noqa(findings, source)
    else:
        noqa_count = 0
    return findings, public_items, noqa_count


def _validate_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    file: str,
    symbol: str,
    *,
    style: str,
    skip_short_docstrings: bool,
    check_types: bool,
    check_asserts: bool,
) -> list[DocstringFinding]:
    """Validate one function/method."""
    doc = ast.get_docstring(node)
    if not doc:
        return [_missing(file, node, symbol)]

    actual_style = detect_style(doc)
    document = parse_docstring(doc, style=actual_style if actual_style != "unknown" else style)
    findings: list[DocstringFinding] = []
    if style != "auto" and actual_style != "unknown" and actual_style != style:
        findings.append(
            DocstringFinding(
                file=file,
                line=node.lineno,
                symbol=symbol,
                code="DOCSTRING_STYLE_MISMATCH",
                severity="warning",
                message=f"Expected {style} style, detected {actual_style}.",
                expected=style,
                found=actual_style,
            )
        )
    if skip_short_docstrings and not document.sections:
        return findings

    is_property = _is_property(node)
    findings.extend(_validate_args(node, document, file, symbol))
    findings.extend(_validate_returns(node, document, file, symbol, require_return=not is_property))
    findings.extend(_validate_raises(node, document, file, symbol, check_asserts=check_asserts))
    findings.extend(_validate_types(node, document, file, symbol, check_types=check_types))
    return findings


def _validate_args(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    document: DocstringDocument,
    file: str,
    symbol: str,
) -> list[DocstringFinding]:
    """Compare documented argument names with the signature."""
    documented = set(_entries(document, "args"))
    expected = _parameter_names(node)
    findings: list[DocstringFinding] = []
    for name in sorted(expected - documented):
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_UNDOCUMENTED_PARAM",
                "error",
                f"Missing Args entry: {name}",
                section="args",
                expected=name,
            )
        )
    for name in sorted(documented - expected):
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_UNKNOWN_PARAM",
                "error",
                f"Documented Args entry does not exist in the signature: {name}",
                section="args",
                found=name,
            )
        )
    return findings


def _validate_returns(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    document: DocstringDocument,
    file: str,
    symbol: str,
    *,
    require_return: bool,
) -> list[DocstringFinding]:
    """Validate Returns/Yields sections."""
    findings: list[DocstringFinding] = []
    returns = _entries(document, "returns")
    yields = _entries(document, "yields")
    if _returns_value(node) and not returns and require_return:
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_MISSING_RETURN",
                "error",
                "Missing Returns section.",
                section="returns",
            )
        )
    if _has_yield(node) and not yields:
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_MISSING_YIELD",
                "error",
                "Missing Yields section.",
                section="yields",
            )
        )
    if yields and not _has_yield(node):
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_UNKNOWN_YIELD",
                "warning",
                "Documented Yields section, but the body does not yield.",
                section="yields",
            )
        )
    return findings


def _validate_raises(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    document: DocstringDocument,
    file: str,
    symbol: str,
    *,
    check_asserts: bool,
) -> list[DocstringFinding]:
    """Compare documented exceptions with ``raise``/``assert`` statements."""
    documented = set(_entries(document, "raises"))
    raised = _raise_names(node)
    has_assert = _has_assert(node)
    known = raised | ({"AssertionError"} if has_assert else set())
    findings: list[DocstringFinding] = []
    if raised and not documented:
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_MISSING_RAISES",
                "warning",
                f"Missing Raises section (found: {', '.join(sorted(raised))}).",
                section="raises",
                expected=", ".join(sorted(raised)),
            )
        )
    for name in sorted(raised - documented):
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_MISSING_RAISES",
                "warning",
                f"Raise not documented in Raises: {name}",
                section="raises",
                expected=name,
            )
        )
    for name in sorted(documented - known):
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_UNKNOWN_RAISE",
                "warning",
                f"Documented exception is never raised: {name}",
                section="raises",
                found=name,
            )
        )
    if check_asserts and has_assert and "AssertionError" not in documented:
        findings.append(
            _finding(
                file,
                node,
                symbol,
                "DOCSTRING_ASSERT_RAISES",
                "warning",
                "AssertionError from assert is not documented.",
                section="raises",
                expected="AssertionError",
            )
        )
    return findings


def _validate_types(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    document: DocstringDocument,
    file: str,
    symbol: str,
    *,
    check_types: bool,
) -> list[DocstringFinding]:
    """Compare documented type hints with annotations when enabled."""
    if not check_types:
        return []
    findings: list[DocstringFinding] = []
    args = _entries(document, "args")
    types = _parameter_types(node)
    for name, entry in args.items():
        expected = types.get(name)
        if expected and not entry.type_hint:
            findings.append(
                _finding(
                    file,
                    node,
                    symbol,
                    "DOCSTRING_MISSING_ARG_TYPE",
                    "warning",
                    f"Missing type hint for argument: {name}",
                    section="args",
                    expected=expected,
                )
            )
        elif (
            expected
            and entry.type_hint
            and _normalize_type(entry.type_hint) != _normalize_type(expected)
        ):
            findings.append(
                _finding(
                    file,
                    node,
                    symbol,
                    "DOCSTRING_ARG_TYPE_MISMATCH",
                    "error",
                    f"Argument type mismatch for {name}: docstring={entry.type_hint}, signature={expected}",
                    section="args",
                    expected=expected,
                    found=entry.type_hint,
                )
            )
    returns = _entries(document, "returns") or _entries(document, "yields")
    return_type = ast.unparse(node.returns) if node.returns is not None else ""
    for entry in returns.values():
        if return_type and not entry.type_hint:
            findings.append(
                _finding(
                    file,
                    node,
                    symbol,
                    "DOCSTRING_MISSING_RETURN_TYPE",
                    "warning",
                    "Missing type hint for return value.",
                    section="returns",
                    expected=return_type,
                )
            )
        elif (
            return_type
            and entry.type_hint
            and _normalize_type(entry.type_hint) != _normalize_type(return_type)
        ):
            findings.append(
                _finding(
                    file,
                    node,
                    symbol,
                    "DOCSTRING_RETURN_TYPE_MISMATCH",
                    "error",
                    f"Return type mismatch: docstring={entry.type_hint}, signature={return_type}",
                    section="returns",
                    expected=return_type,
                    found=entry.type_hint,
                )
            )
    return findings


def _entries(document: DocstringDocument, kind: str) -> dict[str, DocstringEntry]:
    """Return merged entries for a section kind."""
    merged: dict[str, DocstringEntry] = {}
    for section in document.sections:
        if section.kind == kind:
            merged.update(section.entries)
    return merged


def _parameter_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """Return signature parameter names, excluding ``self``/``cls``."""
    return set(_parameter_types(node))


def _parameter_types(node: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, str]:
    """Return parameter names mapped to normalized annotation text."""
    args = node.args
    result: dict[str, str] = {}
    for arg in args.posonlyargs + args.args + args.kwonlyargs:
        if arg.arg not in _HELPERS:
            result[arg.arg] = ast.unparse(arg.annotation) if arg.annotation is not None else ""
    if args.vararg is not None:
        result[args.vararg.arg] = (
            ast.unparse(args.vararg.annotation) if args.vararg.annotation else ""
        )
    if args.kwarg is not None:
        result[args.kwarg.arg] = ast.unparse(args.kwarg.annotation) if args.kwarg.annotation else ""
    return result


def _normalize_type(value: str | None) -> str:
    """Normalize common typing spellings for comparison."""
    if not value:
        return ""
    text = re.sub(r"\s+", "", value.strip().strip("`"))
    text = text.replace("typing.", "").replace("NoneType", "None")
    for old, new in _TYPE_ALIASES.items():
        text = text.replace(old + "[", new + "[")
    text = re.sub(r"Optional\[([^\]]+)\]", r"\1|None", text)
    match = re.fullmatch(r"Union\[(.+)\]", text)
    if match:
        text = "|".join(match.group(1).split(","))
    return text


def _returns_value(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return whether the body contains a value-returning ``return``."""
    return any(
        isinstance(child, ast.Return)
        and child.value is not None
        and not (isinstance(child.value, ast.Constant) and child.value.value is None)
        for child in _body_nodes(node)
    )


def _has_yield(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return whether the body yields."""
    return any(isinstance(child, (ast.Yield, ast.YieldFrom)) for child in _body_nodes(node))


def _has_assert(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return whether the body contains an assert statement."""
    return any(isinstance(child, ast.Assert) for child in _body_nodes(node))


def _raise_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """Collect direct exception names from ``raise`` statements."""
    names: set[str] = set()
    for child in _body_nodes(node):
        if not isinstance(child, ast.Raise) or child.exc is None:
            continue
        exc = child.exc
        if isinstance(exc, ast.Call):
            exc = exc.func
        if isinstance(exc, ast.Name):
            names.add(exc.id)
        elif isinstance(exc, ast.Attribute):
            names.add(exc.attr)
    return names


def _body_nodes(node: ast.AST) -> list[ast.AST]:
    """Walk a function body without descending into nested functions/classes."""
    result: list[ast.AST] = []
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        result.append(child)
        result.extend(_body_nodes(child))
    return result


def _is_public(name: str, include_private: bool) -> bool:
    """Return whether a symbol should be checked."""
    if name == "__init__":
        return True
    return include_private or not name.startswith("_")


def _is_overload(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return whether a function is a typing overload stub."""
    return any(
        (isinstance(item, ast.Name) and item.id == "overload")
        or (isinstance(item, ast.Attribute) and item.attr == "overload")
        for item in node.decorator_list
    )


def _is_property(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return whether the outer decorator makes this a property accessor."""
    if not node.decorator_list:
        return False
    outer = node.decorator_list[0]
    names = {"property", "cached_property", "setter", "deleter"}
    return (isinstance(outer, ast.Name) and outer.id in names) or (
        isinstance(outer, ast.Attribute) and outer.attr in names
    )


def _finding(
    file: str,
    node: ast.AST,
    symbol: str,
    code: str,
    severity: str,
    message: str,
    *,
    section: str | None = None,
    expected: str | None = None,
    found: str | None = None,
) -> DocstringFinding:
    """Build a finding."""
    return DocstringFinding(
        file=file,
        line=getattr(node, "lineno", 1),
        symbol=symbol,
        code=code,
        severity=severity,
        message=message,
        section=section,
        expected=expected,
        found=found,
        end_line=_docstring_end(node),
    )


def _docstring_end(node: ast.AST) -> int | None:
    """Return the closing line of a function/class docstring."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return None
    if not node.body:
        return None
    first = node.body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
        if isinstance(first.value.value, str):
            return getattr(first.value, "end_lineno", None)
    return None


def _missing(file: str, node: ast.AST, symbol: str) -> DocstringFinding:
    """Build a missing-docstring finding."""
    return _finding(
        file, node, symbol, "DOCSTRING_MISSING", "warning", "Public item is missing a docstring."
    )


def _filter_noqa(
    findings: list[DocstringFinding], source: str
) -> tuple[list[DocstringFinding], int]:
    """Suppress findings annotated with ``# noqa: DOCSTRING_*``."""
    lines = source.splitlines()
    suppressed = 0
    kept: list[DocstringFinding] = []
    for finding in findings:
        start = max(1, finding.line)
        end = max(start, finding.end_line or start)
        matches = [
            _NOQA_RE.search(lines[line - 1])
            for line in range(start, min(end, len(lines)) + 1)
            if 0 < line <= len(lines)
        ]
        if any(
            match
            and (
                not (match.group(1) or "").strip()
                or finding.code
                in {item.strip() for item in (match.group(1) or "").split(",") if item.strip()}
            )
            for match in matches
            if match
        ):
            suppressed += 1
            continue
        kept.append(finding)
    return kept, suppressed


def _iter_symbols(
    node: ast.AST, prefix: str = ""
) -> list[tuple[ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, str]]:
    """Return function/class nodes with their dotted symbol names."""
    result: list[tuple[ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef, str]] = []
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbol = f"{prefix}{child.name}"
            result.append((child, symbol))
            result.extend(_iter_symbols(child, f"{symbol}."))
        elif isinstance(child, ast.ClassDef):
            symbol = f"{prefix}{child.name}"
            result.append((child, symbol))
            result.extend(_iter_symbols(child, f"{symbol}."))
        else:
            result.extend(_iter_symbols(child, prefix))
    return result
