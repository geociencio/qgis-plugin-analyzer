# Active Tasks — Phase: Baseline Null Fix (COMPLETE — v1.21.1)

Reference: `docs/reports/DEEP_ANALYSIS_v1.15.0_DEAD_CODE_DUPLICATION.md`

## Goal 1: Deep-Analysis Backlog (v1.15.1)
- [x] P0 — reconnect `security_rules` + regression test <!-- id: 1.1 -->
- [x] P1 — `SCOPE_RULES` SSoT; reuse `I18N_METHODS`; delete dead code <!-- id: 1.2 -->
- [x] P2 — reduce CC (`run`/`visit_For`/`visit_Constant`); drop unused validators <!-- id: 1.3 -->
- [x] P3 — raise coverage graph/serve/fixer/summary (75→86%); CI floor 80 <!-- id: 1.4 -->

## Goal 2: Releases
- [x] v1.15.1 — bump, CHANGELOG, release notes, README, tag, push, GitHub Release <!-- id: 2.1 -->
- [x] v1.15.2 — fix `B102`/`B307` attribute-call false positives + release docs/CI <!-- id: 2.2 -->
- [x] v1.16.0 — module splits, incremental cache (`--no-cache`), unified rule registry + generated `RULES.md`, severity/i18n reconciliation; **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.4 -->
- [x] v1.17.0 — portal gate integration (Flake8, real Bandit/detect-secrets/Flake8, `security --json`, portal profile, `METADATA_*` rules, 25 MB informational); **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.5 -->
- [x] v1.18.0 — ignore files, `--exclude`/`--scope`, default `docs/`/`tests/` excludes; **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.6 -->
- [x] v1.18.1 — distribution boundary fix (clean wheel/sdist); **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.7 -->
- [x] v1.19.0 — per-connection SIGNAL_LEAK resolver; **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.8 -->
- [x] v1.19.1 — issue #1 fixes (sender scope, tuple loops, lifetime propagation); **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.9 -->
- [x] v1.19.2 — follow-up fixes (R4 parent, R5 list loops, R6 pairing); **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.10 -->
- [x] v1.19.3 — canonical CLI entry point (`analyzer.main:main`), `python -m analyzer`; **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.11 -->
- [x] v1.20.0 — native `docs validate` (Args/Returns/Raises, Google/NumPy/Sphinx, JSON/strict); **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.12 -->
- [x] v1.21.0 — phase 2: types, yields/assert, baseline, noqa, config; **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.13 -->
- [x] v1.21.1 — baseline null normalization (issue #2); **GitHub + PyPI** (CI `publish-pypi`) <!-- id: 2.14 -->
- [x] PyPI uploads verified live (1.15.2, 1.16.0) <!-- id: 2.3 -->

## Goal 3: Docs
- [x] README deep update; comparison → `docs/research/COMPARISON_VS_ALTERNATIVES.md` <!-- id: 3.1 -->
- [x] README badges refreshed; `RULES.md` generated; DEVELOPMENT_LOG + release notes for v1.16.0 <!-- id: 3.2 -->

## Goal 4: Agentic Framework Maintenance (2026-10-19)
- [x] Repository + `agentic-forge` audits (`docs/reports/DEEP_ANALYSIS_v1.16.0_REPOSITORY_AUDIT.md`, `DEEP_ANALYSIS_AGENTIC_FORGE_v1.2.0.md`) <!-- id: 5.1 -->
- [x] `agentic-forge` v1.3.0 bump (`b41facd`); v1.4.1 bump (`a98f5a8`); v1.4.2 hotfix bump (`b98186a`) <!-- id: 5.2 -->
- [x] `forge.toml` project-command contract + `strict_agent_system = true`; `AGENTS.md` qa-docker → testing-standards + `/i18n-maintenance` <!-- id: 5.3 -->
- [x] v1.3.0/v1.4.1/v1.4.2 delta reports under `docs/reports/` <!-- id: 5.4 -->

## Goal 5: Upstream Gate Integration — Analyzer P0 + P1 (2026-10-25)
- [x] Flake8 adapter + `analyze --flake8/--linters`; `flake8_findings`/`flake8_metadata` <!-- id: 6.1 -->
- [x] `security --tools bandit,detect-secrets,flake8 --json --fail-on`; scope/`--deep` fix <!-- id: 6.2 -->
- [x] 25 MB source-tree rule moved to informational; `constraint_warnings` <!-- id: 6.3 -->
- [x] Optional extras `[flake8]`, `[security]`, `[portal]` + README/CHANGELOG/tests <!-- id: 6.4 -->
- [x] Portal profile (`linters`, `security_tools`, `security_fail_on`, `metadata_rules`, `fail_on`) with CLI > profile > default precedence <!-- id: 6.5 -->
- [x] `METADATA_*` catalog rules (repository, version, QGIS4, supportsQt6, category) + metadata scope <!-- id: 6.6 -->
- [x] qgis-manage P0 artifact layer (`validate --zip`, `package --repo-check`) — implemented in the sibling repository (v0.13.0+) <!-- id: 6.7 -->
- [ ] P2: JSON schema snapshots, real-tool CI job, `flake8_config` wiring <!-- id: 6.8 -->

## Goal 6: Ignore Files, Default Excludes & CLI Scopes (2026-10-25)
- [x] Ordered `.gitignore`/`.qgisignore`/`.analyzerignore` matcher with `!` negation and last-match-wins <!-- id: 7.1 -->
- [x] Default excludes for `docs/`, `tests/`, `.venv/`, `build/`; size/discovery/scoring respected <!-- id: 7.2 -->
- [x] `--exclude` on `analyze`/`security`/`fix` + profile `exclude`; `--scope` on `analyze` with positional compatibility <!-- id: 7.3 -->
- [x] External lint/security findings filtered by the same matcher; tests/docs updated <!-- id: 7.4 -->

## Goal 7: Distribution Boundary (2026-11-01)
- [x] Explicit setuptools src-layout discovery; no top-level `__init__.py` in the wheel <!-- id: 8.1 -->
- [x] `MANIFEST.in` prunes tests/docs/scripts/agent state/generated reports; sdist only tool source + install metadata <!-- id: 8.2 -->
- [x] `tests/test_packaging.py` regression guards; wheel/sdist installed in fresh venvs <!-- id: 8.3 -->

## Goal 8: SIGNAL_LEAK Resolution (2026-11-01)
- [x] Cacheable collector (aliases, loops, receiver/slot, connection type, lifetime hints) <!-- id: 9.1 -->
- [x] Project-level resolver (scope, duplicates, UniqueConnection, cross-module low) <!-- id: 9.2 -->
- [x] `signal_connections` JSON, `--signals`, profile config and opt-in `emit` issue <!-- id: 9.3 -->
- [x] Collector/resolver/lifetime/integration tests; catalog + RULES.md updated <!-- id: 9.4 -->
- [x] Issue #1 fixes: sender-scoped slot-less disconnect, tuple loop expansion, container/parent lifetime propagation <!-- id: 9.5 -->

## Deferred Follow-ups (all completed)
- [x] Module splits (engine/fixer/summary_reporter/commands ≤ 400 lines; `docs/plans/implementation_plan_module_splits.md`) <!-- id: 4.1 -->
- [x] Fase 6 — unified rule registry; `RULES.md` autogenerated (`docs/plans/implementation_plan_rule_registry.md`) <!-- id: 4.2 -->
- [x] Fase 2.2 — incremental cache + `--no-cache` (`docs/plans/implementation_plan_incremental_cache.md`) <!-- id: 4.3 -->
- [x] Self-analysis noise cleanup (80 → 10 findings, all LOW) <!-- id: 4.4 -->
- [x] Standards alignment: catalog severity, i18n gate for generic projects, Forge metrics baseline, CLI/test hygiene, docstrings/type hints 100% <!-- id: 4.5 -->

## Operational Status
- **Active Phase**: None — **v1.21.1 released on GitHub + PyPI**; **agentic-forge v1.4.2** adopted (`b98186a`).
- **Current Metrics**: 365/365 tests; `ruff` + `mypy` clean; self-analysis `--max-cc 15` green (max func CC 13); Module Stability 53.8 · Maintainability 99.9 · Security 100.0; type hints **100%** · docstrings **100%**. Remaining self-run issues: **10 LOW** (`SPAGHETTI_CODE` 8, `GOD_OBJECT` 2 — core-class refactor deferred).
- **Known**: none blocking. The former 5 `forge.py metrics validate` false positives were fixed upstream (agentic-forge v1.3.0+); v1.4.2 `metrics validate` is green (38 files). Upstream framework follow-ups: standalone CI is still red on 2 consumer-coupled tests and structural-checklist coverage is partial (see `next_steps.md`).
