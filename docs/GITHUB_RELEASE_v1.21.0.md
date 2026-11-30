# v1.21.0: Docstring Validation Phase 2 🧠

Minor release. Extends `docs validate` with type-hint comparison, yields/assert
rules, baseline adoption, inline `# noqa`, properties and profile configuration.

## Added

- **`--check-types`** (opt-in): compares documented argument/return types with
  annotations. Normalizes `Optional[T]` / `T | None`, `List` / `list`,
  `Dict` / `dict`, `Tuple` / `tuple` and `Set` / `set`.
- **`DOCSTRING_MISSING_YIELD` / `DOCSTRING_UNKNOWN_YIELD`**.
- **`DOCSTRING_ASSERT_RAISES`** for undocumented `AssertionError`.
- **Baseline**:
  ```bash
  qgis-analyzer docs validate . --baseline docs-baseline.json --generate-baseline
  qgis-analyzer docs validate . --baseline docs-baseline.json --strict
  ```
  Stable keys: `file + symbol + code + section + expected`; line changes do not
  break suppression.
- **`# noqa: DOCSTRING_*`** on the definition or the docstring closing line.
- **`DOCSTRING` profile config**:
  ```toml
  [tool.qgis-analyzer.profiles.default.rules.DOCSTRING]
  style = "auto"
  strict = false
  check_types = false
  check_asserts = true
  noqa = true
  baseline = ""
  ignore_codes = []
  ignore_paths = []
  ```
- **JSON counters**: `baseline_ignored`, `noqa_ignored`; `schema_version` stays 1.

## Changed

- Docstring entries now retain `name`, `type_hint` and `description` separately.
- `@property`/`@setter`/`@deleter` no longer require a `Returns` section.
- `--check-asserts` defaults to `true`; `--check-types` defaults to `false`.

## Deferred

- `--fix` / `format-docstring`.
- Class attributes (`DOC6xx`) and stubs `.pyi`.
- Optional `pydoclint` backend.

## Verification

```bash
qgis-analyzer docs validate . --check-types --json
qgis-analyzer docs validate . --baseline .docs-baseline.json --strict
```

## Quality

- **364 tests**, 90% coverage; `ruff check` + `mypy src/` clean.
- Self-analysis `--max-cc 15` green with 10 LOW findings.
- Rule catalog: **56** rules; Module Stability 53.8 · Maintainability 99.9 ·
  Security 100.0.

## Upgrade

```bash
pip install --upgrade qgis-plugin-analyzer
```
