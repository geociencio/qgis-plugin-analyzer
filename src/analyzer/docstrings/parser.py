"""Parse Google, NumPy and Sphinx docstrings without third-party dependencies."""

from __future__ import annotations

import re

from .models import DocstringDocument, DocstringSection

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
_SPHINX_PREFIXES = (":param ", ":type ", ":returns:", ":rtype:", ":yield:", ":raises ")
_ARG_RE = re.compile(r"^(\*{0,2}[A-Za-z_]\w*)\s*(?:\([^)]*\))?\s*:\s*(.*)$")
_RAISE_RE = re.compile(r"^([A-Za-z_][\w.]*)\s*:\s*(.*)$")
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
        style
        for style, matched in (("google", google), ("numpy", numpy), ("sphinx", sphinx))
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
    """Create a section with mutable entries (the dataclass is frozen)."""
    return DocstringSection(kind=kind, entries={}, line=line)


def _append(section: DocstringSection, key: str, value: str) -> None:
    """Append a value to a section entry, supporting multiline descriptions."""
    if key in section.entries and section.entries[key]:
        section.entries[key] = f"{section.entries[key]}\n{value}".strip()
    else:
        section.entries[key] = value


def _add_google_entry(section: DocstringSection, stripped: str, last_key: str | None) -> str | None:
    """Add one Google entry and return the key used for continuation lines."""
    if section.kind == "args":
        match = _ARG_RE.match(stripped)
        if match:
            key, value = match.groups()
            _append(section, key.lstrip("*"), value)
            return key.lstrip("*")
    elif section.kind == "raises":
        match = _RAISE_RE.match(stripped)
        if match:
            key, value = match.groups()
            _append(section, key, value)
            return key
    elif section.kind in {"returns", "yields"}:
        key = "return" if section.kind == "returns" else "yield"
        _append(section, key, stripped)
        return key
    if last_key:
        _append(section, last_key, stripped)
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
        if not stripped:
            continue
        header = stripped[:-1].lower() if stripped.endswith(":") else stripped.lower()
        if _at_base(line, base) and stripped.endswith(":") and header in _GOOGLE_HEADERS:
            current = _new_section(_GOOGLE_HEADERS[header], index)
            sections.append(current)
            last_key = None
            continue
        if _at_base(line, base) and current is not None:
            current = None
            last_key = None
            continue
        if current is not None:
            last_key = _add_google_entry(current, stripped, last_key)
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
            key, value = match.groups()
            _append(section, key.lstrip("*"), value)
            return key.lstrip("*")
    elif section.kind == "raises":
        if last_key:
            _append(section, last_key, stripped)
            return last_key
        name = stripped.partition(":")[0].strip()
        if name:
            _append(section, name, stripped.partition(":")[2].strip())
            return name
    elif section.kind in {"returns", "yields"}:
        key = "return" if section.kind == "returns" else "yield"
        _append(section, key, stripped)
        return key
    if last_key:
        _append(section, last_key, stripped)
    return last_key


def _parse_sphinx(doc: str) -> list[DocstringSection]:
    """Parse Sphinx field-list docstrings."""
    lines = doc.splitlines()
    base = _base_indent(lines)
    sections: dict[str, DocstringSection] = {}
    for index, line in enumerate(lines, start=1):
        if _at_base(line, base):
            _add_sphinx_line(sections, line.strip(), index)
    return list(sections.values())


def _add_sphinx_line(sections: dict[str, DocstringSection], stripped: str, index: int) -> None:
    """Add one Sphinx field line to the matching section."""
    if stripped.startswith(":param "):
        section = sections.setdefault("args", _new_section("args", index))
        _add_sphinx_param(section, stripped[len(":param ") :])
    elif stripped.startswith(":returns:"):
        section = sections.setdefault("returns", _new_section("returns", index))
        _append(section, "return", stripped[len(":returns:") :].strip())
    elif stripped.startswith(":yield:"):
        section = sections.setdefault("yields", _new_section("yields", index))
        _append(section, "yield", stripped[len(":yield:") :].strip())
    elif stripped.startswith(":raises "):
        section = sections.setdefault("raises", _new_section("raises", index))
        content = stripped[len(":raises ") :]
        name, _, value = content.partition(":")
        _append(section, name.strip(), value.strip())


def _add_sphinx_param(section: DocstringSection, content: str) -> None:
    """Parse ``:param [type] name: description`` into an argument entry."""
    head, _, value = content.partition(":")
    tokens = head.split()
    if tokens:
        _append(section, tokens[-1], value.strip())
