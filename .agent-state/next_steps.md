# Next Steps — Handover (2026-11-30, v1.21.1)

## Session 2026-11-30 — `docs_validate_phase2`

Completed and released `docs validate` phase 2 after analysing pydoclint and
the other docstring tools. No work is pending on the release line.

### Completed
- Native phase 1 (`docs validate`, Args/Returns/Raises, Google/NumPy/Sphinx,
  JSON/strict) released as **v1.20.0**.
- Phase 2 released as **v1.21.0**:
  - `DocstringEntry` with name/type/description.
  - `--check-types` (off by default) with `Optional[T]`/`T | None` normalization.
  - `DOCSTRING_MISSING_YIELD` / `DOCSTRING_UNKNOWN_YIELD`.
  - `DOCSTRING_ASSERT_RAISES` (warning by default).
  - `@property`/`@setter`/`@deleter` do not require `Returns`.
  - JSON baseline (`--baseline`, `--generate-baseline`,
    `--auto-regenerate-baseline`).
  - `# noqa: DOCSTRING_*` on definition or docstring closing line.
  - `DOCSTRING` profile config and `--profile`.
  - Additive JSON `baseline_ignored` / `noqa_ignored`.
- 365 tests, 90% coverage, 37 framework tests; v1.21.1 fixes issue #2.
- `ruff`, `mypy`, self-analysis (`--max-cc 15`) and release gates green.
- GitHub + PyPI: **v1.21.0**.

### How to Resume
1. Run `/start-session`.
2. Read `docs/maintenance/session_2026-11-30_docs_validate_phase2.md` and `docs/releases/notes/v1.21.1.md`.
3. If continuing the docs work, create the **phase 3** plan; do not reopen
   phase 2.

## Remaining / Next
- [ ] **Phase 3 (docs validate)**: `--fix`/`format-docstring`, class attributes,
  stubs `.pyi`, optional `pydoclint` backend.
- [ ] **P2**: JSON schema snapshots, a CI job with the real `[portal]` extras,
  and `flake8_config` wiring.
- [ ] **Optional**: decompose the two core classes to clear the last 10 LOW
  findings (`SPAGHETTI_CODE` 8, `GOD_OBJECT` 2).
- [ ] **Optional**: unify `CompositeVisitor._active_visitors` with `SCOPE_RULES`.

## Known Issues
None blocking. `docs validate` is informational by default; `--strict` exits 1.
Type comparison is textual/normalized, not import-resolving.

## Technical Debt
- Coverage: keep incremental gains (CI floor 80%; currently 90.09%).
- Optional core-class decomposition.

## Watch-outs
- **Phase 1/2 contract**: `schema_version` stays 1; JSON additions are additive.
- **`--check-types`** is opt-in; do not make it default without a migration note.
- **Baseline keys** are file + symbol + code + section + expected (no line).
- **`# noqa`** supports definition and docstring closing lines only.
- **`--fix`** belongs to phase 3; pydoclint also separates validation from
  `format-docstring`.
- **Release pipeline**: tag → draft → publish → PyPI (`publish-pypi`).
