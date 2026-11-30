# v1.20.0: Docstring Validation 📄

Minor release. Adds a native `docs validate` command for checking `Args`,
`Returns`/`Yields` and `Raises` against the real signature and function body.
Google, NumPy and Sphinx styles are supported without new runtime dependencies.

## Added

```bash
qgis-analyzer docs validate [path]
  --style {auto,google,numpy,sphinx}
  --strict
  --json
  --include-private
  --skip-short-docstrings
  --exclude PATTERN
```

- Undocumented and unknown parameters.
- Missing `Returns`/`Yields` when the body produces a value.
- Missing and unknown `Raises`.
- Style mismatch and mixed-style detection.
- Additive `qgis-analyzer-docs` JSON envelope (`schema_version: 1`) for CI.

## Changed

- `MetricsVisitor` now uses the native style detector instead of a regex,
  fixing false `Unknown` results for NumPy and Sphinx.
- `docs validate` is independent of scoring: it does not change
  `project_context.json`, `RULES.md` or existing scores.

## Deferred

- `--fix` / `format-docstring`.
- Baseline and `# noqa`.
- Type-hint comparison (`--check-types`).
- Class attributes and stub files (`.pyi`).
- Optional `pydoclint` backend.

## Verification

```bash
qgis-analyzer docs validate . --style=google --strict
qgis-analyzer docs validate . --json
```

## Upgrade

```bash
pip install --upgrade qgis-plugin-analyzer
```

## Quality

- **345 tests**, 89.8% coverage; `ruff check` + `mypy src/` clean.
- Self-analysis `--max-cc 15` green with 10 LOW findings.
- Rule catalog: **56** rules; Module Stability 54.1 · Maintainability 99.9 ·
  Security 100.0.
