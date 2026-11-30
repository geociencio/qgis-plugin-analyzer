"""Validate docstring sections against function signatures and bodies."""

from __future__ import annotations

import ast
from pathlib import Path

from .models import DocstringDocument, DocstringFinding
from .parser import detect_style, parse_docstring

_HELPERS = {"self", "cls"}


def validate_file(
    path: Path,
    rel_path: str,
    *,
    style: str = "auto",
    include_private: bool = False,
    skip_short_docstrings: bool = False,
) -> tuple[list[DocstringFinding], int]:
    """Validate one Python file and return ``(findings, public_items)``."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError) as exc:
        line = getattr(exc, "lineno", 1) or 1
        return [
            DocstringFinding(
                file=rel_path,
                line=line,
                symbol="<module>",
                code="DOCSTRING_SYNTAX_ERROR",
                severity="error",
                message=f"Could not parse file: {exc}",
            )
        ], 0
    return validate_tree(
        tree,
        rel_path,
        style=style,
        include_private=include_private,
        skip_short_docstrings=skip_short_docstrings,
    )


def validate_tree(
    tree: ast.Module,
    file: str,
    *,
    style: str = "auto",
    include_private: bool = False,
    skip_short_docstrings: bool = False,
) -> tuple[list[DocstringFinding], int]:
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
            doc = ast.get_docstring(node)
            if not doc:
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
            )
        )
    return findings, public_items


_SymbolNode = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef


def _iter_symbols(node: ast.AST, prefix: str = "") -> list[tuple[_SymbolNode, str]]:
    """Return function/class nodes with their dotted symbol names."""
    result: list[tuple[_SymbolNode, str]] = []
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


def _validate_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    file: str,
    symbol: str,
    *,
    style: str,
    skip_short_docstrings: bool,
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

    findings.extend(_validate_args(node, document, file, symbol))
    findings.extend(_validate_returns(node, document, file, symbol))
    findings.extend(_validate_raises(node, document, file, symbol))
    return findings


def _validate_args(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    document: DocstringDocument,
    file: str,
    symbol: str,
) -> list[DocstringFinding]:
    """Compare documented argument names with the signature."""
    documented = _normalized(_entries(document, "args"))
    expected = _parameter_names(node)
    findings: list[DocstringFinding] = []
    for name in sorted(expected - documented):
        findings.append(
            DocstringFinding(
                file=file,
                line=node.lineno,
                symbol=symbol,
                code="DOCSTRING_UNDOCUMENTED_PARAM",
                severity="error",
                message=f"Missing Args entry: {name}",
                section="args",
                expected=name,
            )
        )
    for name in sorted(documented - expected):
        findings.append(
            DocstringFinding(
                file=file,
                line=node.lineno,
                symbol=symbol,
                code="DOCSTRING_UNKNOWN_PARAM",
                severity="error",
                message=f"Documented Args entry does not exist in the signature: {name}",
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
) -> list[DocstringFinding]:
    """Require Returns/Yields when the body produces a value."""
    body_returns = _returns_value(node)
    body_yields = _has_yield(node)
    section_kind = "yields" if body_yields else "returns"
    if body_returns or body_yields:
        if not _entries(document, section_kind):
            label = "Yields" if body_yields else "Returns"
            return [
                DocstringFinding(
                    file=file,
                    line=node.lineno,
                    symbol=symbol,
                    code="DOCSTRING_MISSING_RETURN",
                    severity="error",
                    message=f"Missing {label} section.",
                    section=section_kind,
                )
            ]
    return []


def _validate_raises(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    document: DocstringDocument,
    file: str,
    symbol: str,
) -> list[DocstringFinding]:
    """Compare documented exceptions with direct ``raise`` statements."""
    documented = _normalized(_entries(document, "raises"))
    raised = _raise_names(node)
    findings: list[DocstringFinding] = []
    if raised and not documented:
        return [
            DocstringFinding(
                file=file,
                line=node.lineno,
                symbol=symbol,
                code="DOCSTRING_MISSING_RAISES",
                severity="warning",
                message=f"Missing Raises section (found: {', '.join(sorted(raised))}).",
                section="raises",
                expected=", ".join(sorted(raised)),
            )
        ]
    for name in sorted(raised - documented):
        findings.append(
            DocstringFinding(
                file=file,
                line=node.lineno,
                symbol=symbol,
                code="DOCSTRING_MISSING_RAISES",
                severity="warning",
                message=f"Raise not documented in Raises: {name}",
                section="raises",
                expected=name,
            )
        )
    for name in sorted(documented - raised):
        findings.append(
            DocstringFinding(
                file=file,
                line=node.lineno,
                symbol=symbol,
                code="DOCSTRING_UNKNOWN_RAISE",
                severity="warning",
                message=f"Documented exception is never raised: {name}",
                section="raises",
                found=name,
            )
        )
    return findings


def _entries(document: DocstringDocument, kind: str) -> dict[str, str]:
    """Return merged entries for a section kind."""
    merged: dict[str, str] = {}
    for section in document.sections:
        if section.kind == kind:
            merged.update(section.entries)
    return merged


def _normalized(entries: dict[str, str]) -> set[str]:
    """Normalize documented names, stripping varargs stars and annotations."""
    return {name.lstrip("*").strip() for name in entries if name.strip()}


def _parameter_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """Return signature parameter names, excluding ``self``/``cls``."""
    args = node.args
    names = [arg.arg for arg in args.posonlyargs + args.args if arg.arg not in _HELPERS]
    names.extend(arg.arg for arg in args.kwonlyargs)
    if args.vararg is not None:
        names.append(args.vararg.arg)
    if args.kwarg is not None:
        names.append(args.kwarg.arg)
    return set(names)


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
    for decorator in node.decorator_list:
        if isinstance(decorator, ast.Name) and decorator.id == "overload":
            return True
        if isinstance(decorator, ast.Attribute) and decorator.attr == "overload":
            return True
    return False


def _missing(file: str, node: ast.AST, symbol: str) -> DocstringFinding:
    """Build a missing-docstring finding."""
    return DocstringFinding(
        file=file,
        line=getattr(node, "lineno", 1),
        symbol=symbol,
        code="DOCSTRING_MISSING",
        severity="warning",
        message="Public item is missing a docstring.",
    )
