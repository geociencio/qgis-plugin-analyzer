"""Parse Google, NumPy and Sphinx docstrings without third-party dependencies."""

from __future__ import annotations

import re
from collections.abc import Callable

from .models import DocstringDocument, DocstringEntry, DocstringSection

_GOOGLE_HEADERS = {
    "args": "args",
    "arguments": "args",
    "keyword args": "args",
    "returns": "returns",
    "return": "returns",
    "yields": "yields",
    "yield": "yields",
    "raises": "raises",
}
_NUMPY_HEADERS = {
    "parameters": "args",
    "returns": "returns",
    "yields": "yields",
    "raises": "raises",
}
_NUMPY_UNDERLINE_MIN = 3
_SPHINX_PREFIXES = (":param ", ":type ", ":returns:", ":rtype:", ":yield:", ":ytype:", ":raises ")
_ARG_RE = re.compile(r"^(\*{0,2}[A-Za-z_]\w*)\s*(?:\(([^)]*)\))?\s*:\s*(.*)$")
_RAISE_RE = re.compile(r"^([A-Za-z_][\w.]*)\s*:\s*(.*)$")
_TYPE_DESC_RE = re.compile(r"^([^:]+):\s*(.*)$")
_NUMPY_ENTRY_RE = re.compile(r"^(\*{0,2}[A-Za-z_]\w*)\s*:\s*(.*)$")


def _base_indent(lines: list[str]) -> int:
    """Return the minimum indentation of non-empty lines."""
    indents = [len(line) - len(line.lstrip()) for line in lines if line.strip()]
    return min(indents) if indents else 0


def _at_base(line: str, base: int) -> bool:
    """Return whether a line starts at the docstring base indentation."""
    return bool(line.strip()) and len(line) - len(line.lstrip()) == base


def detect_style(doc: str) -> str:
    """Detect a docstring style by base-indentation section markers."""
    lines = doc.splitlines()
    base = _base_indent(lines)
    google = any(
        _at_base(line, base)
        and line.strip().endswith(":")
        and line.strip()[:-1].lower() in _GOOGLE_HEADERS
        for line in lines
    )
    numpy = any(
        _at_base(line, base)
        and index + 1 < len(lines)
        and _at_base(lines[index + 1], base)
        and set(lines[index + 1].strip()) == {"-"}
        and len(lines[index + 1].strip()) >= _NUMPY_UNDERLINE_MIN
        for index, line in enumerate(lines)
        if line.strip().rstrip(":").lower() in _NUMPY_HEADERS
    )
    sphinx = any(
        _at_base(line, base) and line.strip().startswith(_SPHINX_PREFIXES) for line in lines
    )
    detected = [
        name
        for name, matched in (("google", google), ("numpy", numpy), ("sphinx", sphinx))
        if matched
    ]
    return detected[0] if len(detected) == 1 else "unknown"


def parse_docstring(doc: str, *, style: str = "auto") -> DocstringDocument:
    """Parse a docstring in the requested or detected style."""
    if not doc or not doc.strip():
        return DocstringDocument(style="unknown", summary="")
    selected = detect_style(doc) if style == "auto" else style
    if selected == "google":
        sections = _parse_google(doc)
    elif selected == "numpy":
        sections = _parse_numpy(doc)
    elif selected == "sphinx":
        sections = _parse_sphinx(doc)
    else:
        sections = []
    return DocstringDocument(
        style=selected if selected in {"google", "numpy", "sphinx"} else "unknown",
        summary=_summary(doc),
        sections=sections,
    )


def _summary(doc: str) -> str:
    """Return the text before the first recognized section."""
    lines = doc.splitlines()
    base = _base_indent(lines)
    summary: list[str] = []
    for line in lines:
        stripped = line.strip()
        if (
            _at_base(line, base)
            and stripped.endswith(":")
            and stripped[:-1].lower() in _GOOGLE_HEADERS
        ):
            break
        if _at_base(line, base) and stripped.startswith(_SPHINX_PREFIXES):
            break
        if stripped:
            summary.append(stripped)
    return " ".join(summary)


def _new_section(kind: str, line: int) -> DocstringSection:
    """Create a section with mutable entries."""
    return DocstringSection(kind=kind, entries={}, line=line)


def _add_entry(
    section: DocstringSection,
    name: str,
    *,
    type_hint: str | None = None,
    description: str = "",
) -> str:
    """Add or extend a structured entry and return its key."""
    key = name.lstrip("*")
    existing = section.entries.get(key)
    if existing is None:
        section.entries[key] = DocstringEntry(
            name=key,
            type_hint=type_hint or None,
            description=description,
        )
        return key
    description = f"{existing.description}\n{description}".strip()
    section.entries[key] = DocstringEntry(
        name=key,
        type_hint=existing.type_hint or type_hint or None,
        description=description,
    )
    return key


def _split_type(value: str) -> tuple[str | None, str]:
    """Split ``type: description`` or treat the value as a type."""
    match = _TYPE_DESC_RE.match(value)
    if match:
        return match.group(1).strip() or None, match.group(2).strip()
    stripped = value.strip()
    if stripped.endswith("."):
        return None, stripped
    return stripped or None, ""


def _add_google_entry(section: DocstringSection, stripped: str, last_key: str | None) -> str | None:
    """Add one Google entry and return the key for continuation lines."""
    if section.kind == "args":
        match = _ARG_RE.match(stripped)
        if match:
            name, type_hint, description = match.groups()
            return _add_entry(section, name, type_hint=type_hint, description=description)
    elif section.kind == "raises":
        match = _RAISE_RE.match(stripped)
        if match:
            name, description = match.groups()
            return _add_entry(section, name, description=description)
    elif section.kind in {"returns", "yields"}:
        key = "return" if section.kind == "returns" else "yield"
        type_hint, description = _split_type(stripped)
        return _add_entry(section, key, type_hint=type_hint, description=description)
    if last_key:
        existing = section.entries[last_key]
        section.entries[last_key] = DocstringEntry(
            name=existing.name,
            type_hint=existing.type_hint,
            description=f"{existing.description}\n{stripped}".strip(),
        )
    return last_key


def _parse_google(doc: str) -> list[DocstringSection]:
    """Parse Google-style sections."""
    lines = doc.splitlines()
    base = _base_indent(lines)
    sections: list[DocstringSection] = []
    current: DocstringSection | None = None
    last_key: str | None = None
    for index, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or not _at_base(line, base):
            if current is not None and stripped:
                last_key = _add_google_entry(current, stripped, last_key)
            continue
        header = stripped[:-1].lower() if stripped.endswith(":") else stripped.lower()
        if stripped.endswith(":") and header in _GOOGLE_HEADERS:
            current = _new_section(_GOOGLE_HEADERS[header], index)
            sections.append(current)
            last_key = None
        else:
            current = None
            last_key = None
    return sections


def _parse_numpy(doc: str) -> list[DocstringSection]:
    """Parse NumPy-style sections."""
    lines = doc.splitlines()
    base = _base_indent(lines)
    headers: list[tuple[int, str]] = []
    for index in range(len(lines) - 1):
        header = lines[index].strip().rstrip(":").lower()
        underline = lines[index + 1].strip()
        if (
            _at_base(lines[index], base)
            and header in _NUMPY_HEADERS
            and _at_base(lines[index + 1], base)
            and set(underline) == {"-"}
            and len(underline) >= _NUMPY_UNDERLINE_MIN
        ):
            headers.append((index, _NUMPY_HEADERS[header]))
    sections: list[DocstringSection] = []
    for position, (start, kind) in enumerate(headers):
        end = headers[position + 1][0] if position + 1 < len(headers) else len(lines)
        section = _new_section(kind, start + 1)
        last_key: str | None = None
        for line in lines[start + 2 : end]:
            stripped = line.strip()
            if stripped:
                last_key = _add_numpy_entry(section, stripped, last_key)
        sections.append(section)
    return sections


def _add_numpy_entry(section: DocstringSection, stripped: str, last_key: str | None) -> str | None:
    """Add one NumPy entry and return the key for continuation lines."""
    if section.kind == "args":
        match = _NUMPY_ENTRY_RE.match(stripped)
        if match:
            name, type_hint = match.groups()
            return _add_entry(section, name, type_hint=type_hint)
    elif section.kind == "raises":
        if last_key:
            return _append_description(section, last_key, stripped)
        name = stripped.partition(":")[0].strip()
        if name:
            return _add_entry(section, name, description=stripped.partition(":")[2].strip())
    elif section.kind in {"returns", "yields"}:
        key = "return" if section.kind == "returns" else "yield"
        existing = section.entries.get(key)
        if existing is None:
            return _add_entry(section, key, type_hint=stripped)
        return _append_description(section, key, stripped)
    return last_key


def _append_description(section: DocstringSection, key: str, description: str) -> str:
    """Append a continuation line to an entry."""
    existing = section.entries[key]
    section.entries[key] = DocstringEntry(
        name=existing.name,
        type_hint=existing.type_hint,
        description=f"{existing.description}\n{description}".strip(),
    )
    return key


def _parse_sphinx(doc: str) -> list[DocstringSection]:
    """Parse Sphinx field-list docstrings."""
    lines = doc.splitlines()
    base = _base_indent(lines)
    sections: dict[str, DocstringSection] = {}
    for index, line in enumerate(lines, start=1):
        if _at_base(line, base):
            _add_sphinx_line(sections, line.strip(), index)
    return list(sections.values())


def _section(sections: dict[str, DocstringSection], kind: str, index: int) -> DocstringSection:
    """Return or create a Sphinx section."""
    if kind not in sections:
        sections[kind] = _new_section(kind, index)
    return sections[kind]


def _add_sphinx_line(sections: dict[str, DocstringSection], stripped: str, index: int) -> None:
    """Dispatch one Sphinx field line to its handler."""
    for prefix, handler in _SPHINX_HANDLERS.items():
        if stripped.startswith(prefix):
            handler(sections, stripped[len(prefix) :], index)
            return


def _sphinx_param(sections: dict[str, DocstringSection], content: str, index: int) -> None:
    """Handle ``:param`` fields."""
    _add_sphinx_param(_section(sections, "args", index), content)


def _sphinx_type(sections: dict[str, DocstringSection], content: str, index: int) -> None:
    """Handle ``:type`` fields."""
    _add_sphinx_type(sections, content, index)


def _sphinx_returns(sections: dict[str, DocstringSection], content: str, index: int) -> None:
    """Handle ``:returns`` fields."""
    _add_entry(_section(sections, "returns", index), "return", description=content.strip())


def _sphinx_rtype(sections: dict[str, DocstringSection], content: str, index: int) -> None:
    """Handle ``:rtype`` fields."""
    _add_sphinx_type(sections, content, index, force="return")


def _sphinx_yield(sections: dict[str, DocstringSection], content: str, index: int) -> None:
    """Handle ``:yield`` fields."""
    _add_entry(_section(sections, "yields", index), "yield", description=content.strip())


def _sphinx_ytype(sections: dict[str, DocstringSection], content: str, index: int) -> None:
    """Handle ``:ytype`` fields."""
    _add_sphinx_type(sections, content, index, force="yield")


def _sphinx_raises(sections: dict[str, DocstringSection], content: str, index: int) -> None:
    """Handle ``:raises`` fields."""
    name, _, value = content.partition(":")
    _add_entry(_section(sections, "raises", index), name.strip(), description=value.strip())


def _add_sphinx_param(section: DocstringSection, content: str) -> None:
    """Parse ``:param [type] name: description`` into an argument entry."""
    head, _, value = content.partition(":")
    tokens = head.split()
    if tokens:
        _add_entry(
            section, tokens[-1], type_hint=" ".join(tokens[:-1]) or None, description=value.strip()
        )


def _add_sphinx_type(
    sections: dict[str, DocstringSection],
    content: str,
    index: int,
    *,
    force: str | None = None,
) -> None:
    """Apply a Sphinx ``:type``/``:rtype``/``:ytype`` field."""
    if force:
        section = _section(sections, "returns" if force == "return" else "yields", index)
        _add_entry(section, force, type_hint=content.strip())
        return
    name, _, type_hint = content.partition(":")
    section = _section(sections, "args", index)
    _add_entry(section, name.strip(), type_hint=type_hint.strip())


_SPHINX_HANDLERS: dict[str, Callable[[dict[str, DocstringSection], str, int], None]] = {
    ":param ": _sphinx_param,
    ":type ": _sphinx_type,
    ":returns:": _sphinx_returns,
    ":rtype:": _sphinx_rtype,
    ":yield:": _sphinx_yield,
    ":ytype:": _sphinx_ytype,
    ":raises ": _sphinx_raises,
}
