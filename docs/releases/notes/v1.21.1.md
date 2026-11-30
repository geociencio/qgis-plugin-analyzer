# v1.21.1: Baseline Null-Normalization Fix 🧷

Patch release for **issue #2**. Fixes `docs validate` baselines containing
`"section": null` / `"expected": null`, which were loaded as the literal string
`"None"` while findings used `""` as the key.

## Fixed

- `load_baseline()` normalizes every field with `None` to `""`.
- `write_baseline()` writes `""` for missing section/expected/found instead of
  `null`.
- Findings such as `DOCSTRING_MISSING`, `DOCSTRING_MISSING_RETURN` and
  `DOCSTRING_MISSING_YIELD` now match their baseline entries and are suppressed.
- `--auto-regenerate-baseline` no longer reintroduces the mismatch.

## Verification

```bash
qgis-analyzer docs validate . \
  --baseline .docs-baseline.json \
  --generate-baseline

qgis-analyzer docs validate . \
  --baseline .docs-baseline.json \
  --no-auto-regenerate-baseline \
  --strict
```

The second command exits 0 when all findings are baselined.

## Quality

- **365 tests**, 90% coverage; `ruff check` + `mypy src/` clean.
- Self-analysis `--max-cc 15` green with 10 LOW findings.
- Rule catalog: **56** rules; Module Stability 53.8 · Maintainability 99.9 ·
  Security 100.0.

## Upgrade

```bash
pip install --upgrade qgis-plugin-analyzer
```
