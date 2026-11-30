# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.21.1] - 2026-11-30

### Fixed
- `docs validate` baselines now normalize `section`/`expected` nulls to empty strings on load and write empty strings in generated JSON. Entries for `DOCSTRING_MISSING`, `DOCSTRING_MISSING_RETURN` and `DOCSTRING_MISSING_YIELD` are suppressed correctly instead of comparing `"None"` with `""` (issue #2).
## [1.21.0] - 2026-11-29

### Added
- `docs validate --check-types` compares documented argument/return types with annotations, normalizing `Optional[T]`/`T | None` and `List`/`list`.
- `DOCSTRING_MISSING_YIELD` / `DOCSTRING_UNKNOWN_YIELD` and `DOCSTRING_ASSERT_RAISES`.
- `--baseline`, `--generate-baseline`, `--auto-regenerate-baseline` with a stable JSON baseline.
- `# noqa: DOCSTRING_*` on the definition or docstring closing line.
- `DOCSTRING` profile config (`style`, `strict`, type/assert/noqa flags, ignore lists, baseline) and `--profile`.
- Additive `baseline_ignored` / `noqa_ignored` JSON counters.

### Changed
- Docstring entries now retain name, type and description separately.
- `@property`/`@setter`/`@deleter` no longer require a `Returns` section.
- `--check-types` remains off by default; `--check-asserts` is on by default.

### Notes
- `--fix`, class attributes and stubs remain phase 3.
- `schema_version` stays 1; no scoring/`RULES.md` change.
## [1.20.0] - 2026-11-29

### Added
- `qgis-analyzer docs validate [path]` validates `Args`, `Returns`/`Yields` and `Raises` against the signature and body, with Google, NumPy and Sphinx parsing (native, no new runtime dependencies).
- `--style`, `--strict`, `--json`, `--include-private`, `--skip-short-docstrings` and `--exclude` for the new command.
- Additive `qgis-analyzer-docs` JSON envelope (`schema_version: 1`) for CI.

### Changed
- `MetricsVisitor` now reuses the native style detector instead of a regex, fixing false `Unknown` styles for NumPy and Sphinx.
- `docs validate` reports `DOCSTRING_*` codes independently; it does not change scoring, `project_context.json` or `RULES.md`.

### Notes
- `--fix`, baseline, `# noqa`, type-hint comparison and class attributes are deferred to later phases.
## [1.19.3] - 2026-11-05

### Added
- `python -m analyzer` now runs the same CLI as the installed `qgis-analyzer` script via `src/analyzer/__main__.py`.

### Changed
- `src/analyzer/cli/__init__.py` is now a pure `CLIApp` re-export; the duplicated `analyzer.cli.main` implementation was removed.
- `analyzer.main:main` remains the only canonical entry point and `pyproject.toml` is unchanged.

## [1.19.2] - 2026-11-01

### Fixed
- **R4**: translated text constructors such as `QRadioButton(self.tr("A"))` are no longer mistaken for `parent`; only an explicit `self`/`parent` argument marks a widget as parented.
- **R5**: `list([...])` / `tuple([...])` loop iterables are unwrapped, so a slot-less or slot-specific disconnect inside `for task in list([self.task])` resolves to the same sender.
- **R6**: tuple-unpacked loops pair each expanded sender with its own slot, instead of reusing the first slot for every disconnect.
- **R3**: `addWidget`/`addTab`/`setWidget` now provide a parent-child lifetime hint for child panels.

## [1.19.1] - 2026-11-01

### Fixed
- `SIGNAL_LEAK` slot-less `disconnect()` now matches only connections from the same sender (issue #1), instead of consuming every pending connection in the class.
- Tuple-unpacked loop targets (`for signal, slot in (...)`) are expanded per iteration.
- Lifetime hints propagate from a disposed container to its child widget connections; explicit custom parents (e.g. `SidePanel(self)`) are classified as `parent_child`.

## [1.19.0] - 2026-11-01

### Added
- **Signal connection analysis**: `SIGNAL_LEAK` now resolves connect/disconnect events per connection, with `file`, `line`, `scope`, `sender`, `receiver`, `slot`, `status`, `confidence`, `lifetime` and `connection_type`. Loop variables, simple aliases, duplicate connections, `Qt.UniqueConnection` and explicit lifetime evidence are handled; `--signals` prints the detailed informational list.
- `[tool.qgis-analyzer.profiles.<profile>.rules.SIGNAL_LEAK]` accepts `emit`, `scope`, `confidence`, `include_benign`, `ignore_senders` and `ignore_paths`.
- `research_metrics.qgis_context.signal_connections` and `qgis_context_summary.signal_connections` provide stable per-connection JSON; `signal_leaks` remains as a deprecated sender-string list.

### Changed
- The summary now labels the signal block as informational and only prints detailed paths with `--signals`; the 🚨 banner is gone.
- Signal collection is cached per module and resolved at project scope, so `scope`/`confidence` changes do not require re-analysis.

## [1.18.1] - 2026-11-01

### Fixed
- **Distribution boundary**: the wheel no longer ships a top-level `__init__.py`, and the sdist prunes `tests/`, `docs/`, `scripts/`, agent state, caches and generated reports. Only the `analyzer` package plus `LICENSE`/`README`/`pyproject.toml` install metadata are distributed.

## [1.18.0] - 2026-10-25

### Added
- **Ignore-file awareness**: the matcher now honors `.gitignore`, `.qgisignore` and `.analyzerignore` in order (defaults → `.gitignore` → `.qgisignore` → `.analyzerignore` → CLI), with gitignore-style `!` negation and last-match-wins.
- **`--exclude PATTERN`** for `analyze`, `security` and `fix` (repeatable or comma-separated; `!` re-includes), plus an `exclude` key in profiles.
- **`--scope`** for `analyze`, preserving the positional `analyze [scope] [path]` form.

### Changed
- Default excludes now include `docs/` and `tests/` (in addition to `.venv/`, `build/`, caches and generated artifacts), so documentation/test trees no longer inflate the source-tree size. Re-include them with `--exclude '!docs/'` or a `!docs/` ignore rule.

## [1.17.0] - 2026-10-25

### Added
- **Flake8 adapter** (`analyzer/flake8_audit.py`): `analyze --flake8` / `--linters ruff,flake8`, JSON output via `flake8-json` with a default-output fallback; findings are normalized to `FLAKE8_<code>` and exposed as `flake8_findings` / `flake8_metadata`.
- **Real security tools**: `security --tools native|bandit|detect-secrets|flake8` runs Bandit, detect-secrets and/or Flake8, normalizes findings (`tool`, `rule_id`, `portal_severity`, `blocking`) and merges them with the native AST/secret findings. Missing tools are reported via `tool_unavailable` and exit `2`.
- **`security --json`** emits a versioned security report (findings, summary, tool status) and `--fail-on critical|warning|info|none` controls the exit code.
- **Metadata rules**: 5 catalog-backed `METADATA_*` checks (`REPOSITORY`, `VERSION`, `QGIS4`, `SUPPORTS_QT6`, `CATEGORY`) evaluated in the `metadata` scope and exposed through `qgis_compliance.best_practices`.
- **Portal profile**: `[tool.qgis-analyzer.profiles.portal]` wires `linters`, `security_tools`, `security_fail_on`, `metadata_rules` and `fail_on`; CLI flags override the profile, which overrides defaults.
- Optional extras: `qgis-analyzer[flake8]`, `[security]` and `[portal]`.

### Changed
- `security` now runs the **security scope** (previously it ran the full `all` scope) and `--deep` controls the native entropy heuristic instead of being a no-op.
- Native `high` findings map to `critical`/blocking for the security gate, so a high-severity finding fails by default.
- `analyze --profile portal` applies the `fail_on` security gate (critical by default in that profile) and includes the metadata rules.
- The source-tree size check is now **informational** (warning); the portal **25 MB** limit belongs to the built ZIP artifact and is enforced by qgis-manage. `repository_compliance` gains `constraint_warnings`, and the QGIS score no longer penalizes the source-tree size.
- `--json` output for `analyze`/`security` keeps logs and progress on stderr.
- JSON envelopes expose an additive `schema: 1` alias next to `schema_version` for qgis-manage compatibility.

### Fixed
- `security` used to ignore its own scope and `--deep`; both are now honored.
- `analyze --json` no longer leaks the project-type log to stdout.
- The Flake8 adapter now detects the `flake8_json_reporter` module shipped by `flake8-json`; previously it always fell back to parsing the default output.
- `detect-secrets` now runs with the target project as its working directory and scans `.`; passing an absolute path previously produced an empty result set.

## [1.16.0] - 2026-10-11

### Added
- **Incremental analysis cache** (`--no-cache` to disable): per-file and content-hash keyed, invalidated by the analyzer version + source fingerprint, the resolved project path and the effective config. Repeated runs reuse unchanged modules; results are returned sorted by path for deterministic output. New `src/analyzer/module_cache.py`.
- **Unified rule registry + generated `RULES.md`**: one catalog (`src/analyzer/rules/`) is the source of truth for all **51** rules (regex + AST/visitor + security + secrets + patterns). `list-rules` lists them all grouped by category and gains `--format text|markdown`; `scripts/generate_rules_md.py` renders `RULES.md`, guarded against drift by tests.
- Security/secret rule ids are now enumerable (`security_check(rule_ids=…)` + `SecurityRegistry.rule_ids()`, `SecretScanner.rule_ids()`).

### Changed
- **Emitted severity now comes from the rule catalog** (per-rule high/medium/low) instead of defaulting every AST issue to `medium`; a profile `rules` entry still overrides per rule.
- **`MISSING_I18N` is no longer emitted for `generic` (non-Qt) projects** under the default `all` scope (an explicit `analyze i18n` still runs it).
- **`list-rules` now covers all 51 rules** (previously the 7 regex QGIS rules only).
- `security` now applies config overrides (`--strict`, `--no-cache`); the `complexity_refactoring` optimization is `medium` priority (was `high`).
- Modules over 400 lines split (`engine`/`fixer`/`summary_reporter`/`commands`); self-analysis noise removed (all missing docstrings/type hints fixed, magic numbers extracted, `NON_PYTHONIC_LOOP` narrowed to index management).

## [1.15.2] - 2026-10-11

### Fixed
- **`B102`/`B307` false positives on attribute calls**: the restored `exec`/`eval` check matched any call whose callee *name* was `exec`/`eval`, so method calls such as `QDialog.exec()` (`dialog.exec()`, `self.dlg.exec()`) and `table.eval()` were reported as builtin arbitrary-code-execution. `check_exec_eval` now flags only bare-name calls (`exec(...)` / `eval(...)`) and ignores attribute/method calls; two regression tests added.

## [1.15.1] - 2026-10-10

### Fixed
- **Security scanning restored**: the Bandit-inspired checks (`eval`/`exec`, unsafe `pickle`, `shell=True`, SQL injection, hardcoded secrets) were never registered because `security_rules` was not imported, so the security registry stayed empty and **no** AST security check ran (silent false negatives, also inherited by `qgis-plugin-manager`). The checks now register on import; added a regression test and the `security` scope lists the real rule ids.

### Changed
- **Single source of truth for scopes**: the scope → rule-id mapping is extracted to `rules/scopes.py` and shared by the engine's filtering and the visitors' reporting gate (removes drift).
- **Dead code removed**: `models/` package, `rules/modernization_rules`, `FixRegistry.get_all_handlers`, `BaseCommand.setup_output_dir` and the unused `validators.calculate_package_size`/`scan_for_binaries`.
- **Complexity reduced**: `ProjectAnalyzer.run` (CC 16→1), `StandardsVisitor.visit_For` (18→1) and `I18nVisitor.visit_Constant` (17→8) split into focused helpers.
- **Test coverage** raised from 75% to 86%; the CI coverage floor is now 80%.

### Docs
- README deep update (accurate features, CI badge, CLI/report contract) and the alternative-comparison section moved to an internal document (`docs/research/COMPARISON_VS_ALTERNATIVES.md`).

## [1.15.0] - 2026-10-10

### Added
- **Transversal `# noqa` opt-out**: any rule can now be suppressed inline with `# noqa` (whole line) or `# noqa: RULE_ID` (single rule), via a reusable `tokenize`-based detector (`analyzer.visitors.noqa`). The legacy `# no-i18n` behavior is preserved.
- **Design patterns & anti-patterns**: new `PatternsVisitor` detects design patterns (`singleton`, `factory`, `observer`, `strategy`, `decorator`, reported in the `patterns` output field) and reports low-severity anti-patterns `GOD_OBJECT`, `SPAGHETTI_CODE`, `MAGIC_NUMBER` and `DEAD_CODE`.
- **Halstead metrics & optimizations**: per-module Halstead metrics (`research_metrics.halstead`) and generic optimization suggestions (`optimizations`: `module_too_large`, `complexity_refactoring`).
- **Configurable workers**: `--workers N` (and the `workers` profile key) control the process pool; files are now batched to reduce IPC overhead. Default `min(4, max(1, cpu-1))`, clamped to `1..4`.
- **CI workflow**: `.github/workflows/ci.yml` runs `ruff check`, `ruff format --check`, `mypy src/`, `pytest` with a coverage floor and the `--max-cc 15` self-analysis gate across Python 3.11–3.13.

### Changed
- **Ruff audit robustness**: Ruff is invoked through the current interpreter (`sys.executable -m ruff`) instead of relying on `PATH`; results now expose `ruff_metadata.tool_unavailable` when the tool cannot run, instead of silently reporting zero findings.
- **Path handling**: `analyze_module_worker`, `audit_qgis_standards`, `calculate_package_size` and `scan_for_binaries` normalize `str`/`pathlib.Path` inputs before calling `.stat()`.
- **Watchdog**: `analysis_results/project_context.json` now always includes `ruff_metadata`; generated artifacts are no longer tracked.

### Fixed
- Refactored `extract_runtime_imports_from_ast`, `apply_fixes` and `handle_analyze` below the CC 15 threshold, so the complexity self-gate is green (0 violations).
- `pytest` now resolves the `src/` layout via `[tool.pytest.ini_options] pythonpath` for both `pytest` and `python -m pytest`.

## [1.14.0] - 2026-09-14

### Added
- **CI Output Contract**: `project_context.json` now embeds `schema_version`, `analyzer_version`, `analyzed_at` and `project_path`. New `--json` flag on `analyze` emits machine-readable JSON to stdout (logs and progress are routed to stderr). New `--include-content` flag controls whether module source is embedded (omitted by default to avoid source leak and reduce output size). Legacy `json/project_context.json` locations now trigger a migration warning.
- **Portable AST i18n Rule**: `I18nVisitor` was rewritten with the portable AST-based rule, recognizing both `self.tr()` and `QCoreApplication.translate()` wrappers, excluding docstrings and technical strings (CSS/HTML, format specifiers, file extensions, colors), and honoring inline `# no-i18n` / `# noqa` exclusions. Per-project configuration via `extra_ignore_calls` / `extra_exact_ignores` under `rules.MISSING_I18N`.
- **Cyclomatic Complexity Gate**: New `--max-cc N` flag on `analyze` fails the analysis with exit code 1 when any function exceeds the threshold, and exposes `cc_gate` / `cc_violations` in `--json` output.
- **Qt6 Migration Rules (QGS4xx parity)**: Added 11 AST-based `QT6_*` rules detecting APIs removed in Qt6 (`qApp`, `QRegExp`, `QDesktopWidget`, removed enums, `QFontMetrics.width()`, `QComboBox.activated[str]`, compiled resources, `addAction` multi-arg, `QVariant()`, legacy `QDateTime` signatures).
- **Stale Cache Detection**: `summary` now detects and reports stale results against the actual analyzed project, showing a human-readable age and changed files.

### Changed
- **Python 3.11 floor**: `requires-python` raised to `>=3.11`; the minimal TOML fallback parser was removed in favor of the standard-library `tomllib`. Type annotations modernized to PEP 585/604 syntax (`list`/`dict`/`X | None`).
- **License metadata**: `pyproject.toml` now uses an SPDX license expression string and drops the deprecated license classifier.

### Fixed
- **Type-hint coverage**: now counts all parameter kinds (positional-only, keyword-only, `*args`, `**kwargs`), not just positional-or-keyword arguments.

## [1.13.2] - 2026-05-25

### Fixed
- **I18n False Positives**: The `I18nVisitor` now recognizes `QCoreApplication.translate()` and `QObject.translate()` as valid i18n wrappers alongside `self.tr()`. Strings wrapped in these calls are no longer flagged as `MISSING_I18N`, eliminating ~80% of i18n false positives in projects using standard Qt translation APIs. Added 11 test cases for wrapper recognition.

## [1.13.1] - 2026-04-26

### Fixed
- **Metadata Synchronization**: Re-synchronized `README.md` metrics and project metadata across all distribution artifacts and GitHub release assets.

## [1.13.0] - 2026-04-26

### Added
- **Test Coverage Blindage**: Achieved 76% global coverage (up from 67%). Core AST visitors and utility modules now feature >95% coverage.
- **New Specialized Visitors**: Extracted `I18nVisitor` from the monolithic `StandardsVisitor` to improve maintainability and precision in translation auditing.

### Changed
- **Architectural Refactor**: Decoupled `ScoringEngine` and `ResultAggregator` from the primary analysis engine, improving modularity and allowing for independent testing of scoring logic.
- **Agentic Standardization**: Fully translated the agentic system (workflows and skills) to English and adapted all developer pipelines for a generic Python package lifecycle.
- **CLI Restructuring**: Renamed internal `cli.py` to `main.py` to eliminate package shadowing and resolve circular dependency warnings in semantic analysis.

### Fixed
- **Scoring Accuracy**: Fixed a critical bug in the `ScoringEngine` where internal AST findings were incorrectly excluded from the final maintainability score. The score now reflects the true state of the codebase (~77/100).
- **Metadata Quality**: Corrected several typos in `pyproject.toml` URLs.

## [1.12.0] - 2026-04-26

### Added
- **Framework Upgrade**: Modernized agentic system to Gen 5 architecture. Integrated English-based workflows, specialized skills (`agentic-memory`, `domain-logic`), and global MCP scripts.
- **Scaffold System**: Added `scaffold` blueprints for QGIS and mining specific plugin generation.

### Changed
- Refactored `.agent` directory, unifying conventions and deleting legacy Spanish workflows.
- Adjusted source codebase via `ruff` checks and code formatting.

### Fixed
- **Cache Staleness**: Fixed an issue where the `summary` command read cached JSON data without warning if the underlying source code was modified.
- **Metrics Accuracy**: Refactored `metrics_visitor.py` to robustly detect return type hints on multi-line function signatures, eliminating false positive `MISSING_TYPE_HINTS` violations.

## [1.11.0] - 2026-04-05

### Added
- **Dynamic Versioning**: Implemented a dynamic version retrieval system in `__init__.py` that automatically reads from `pyproject.toml` in development environments, eliminating hardcoded version strings.

### Fixed
- **Project Type Detection**: Fixed a critical bug where QGIS plugins were incorrectly detected as `GENERIC` projects if `metadata.txt` was ignored in `.analyzerignore`. Detección de metadatos ahora tiene prioridad sobre las reglas de ignorado.
- **Engine Logs**: Reduced redundant "Project type" logging messages during analysis.

## [1.10.1] - 2026-03-20

### Fixed
- **Metrics Accuracy**: Added support for `ast.AsyncFunctionDef` parsing in `MetricsVisitor`, rectifying a statistical skew where heavily asynchronous plugins incorrectly showed artificially lowered return type hint coverage.

## [1.10.0] - 2026-02-18

### Fixed
- **Architectural Analysis**: Eliminated false positives in circular dependency detection (`DependencyGraph`) by:
    - Excluding `TYPE_CHECKING` imports from the graph.
    - Implementing canonical deduplication for reported cycles.
    - Validating file existence during import resolution.
- **Module Stability Score**: Fixed a critical bug where the score dropped to 0/100 in large projects due to phantom cycles.

## [1.9.0] - 2026-02-15

### Added
- **Specialized Analysis Subcommands**: Implemented targeted analysis scopes for more efficient auditing:
    - `analyze i18n [path]`: Internationalization and translation audit
    - `analyze security [path]`: Security vulnerability scanning
    - `analyze performance [path]`: Performance and UI blocking detection
    - `analyze architecture [path]`: Dependency and coupling analysis
    - `analyze metadata [path]`: QGIS metadata validation
    - Full backward compatibility maintained with legacy `analyze [path]` syntax
- **CLI Commands Roadmap**: Comprehensive 3-phase implementation plan for future CLI enhancements documented in `docs/research/CLI_COMMANDS_ROADMAP.md`

### Changed
- **Scope-Based Filtering**: Enhanced analysis engine to filter issues based on selected scope throughout the entire pipeline
- **Visitor Architecture**: Extended all visitors to support scope-aware analysis with minimal overhead

### Technical Details
- Manual argument dispatch in `AnalyzeCommand` for subcommand detection
- Scope parameter propagation through worker context to all visitors
- Issue filtering at multiple levels: visitor reporting, composite aggregation, and final result building
- Zero breaking changes - all existing scripts and workflows remain compatible

### Verification
- `analyze i18n .` → 1,150 issues (MISSING_I18N only)
- `analyze .` → 1,266 issues (all types, legacy compatible)

## [1.8.0-beta.1] - 2026-02-14

### Added
- **I18n Differentiation**:
    - **Docstring Detection**: Standalone string constants (docstrings and standalone expression strings) are now explicitly excluded from `MISSING_I18N` analysis.
    - **Improved UI String Heuristics**: Enhanced detection to include single-word UI labels with punctuation (e.g., `"Name:"`, `"Error!"`), improving accuracy for translation candidates.

### Fixed
- **I18n False Positives**: Resolved issue where developer documentation (docstrings) was incorrectly flagged as missing translation.


### Added
- **Engine Performance Upgrades**:
    - **Single-Pass AST Traversal**: Refactored `CompositeVisitor` to a hook-based model (`enter_node`/`exit_node`), visiting each AST node exactly once.
    - **Worker Context Sharing**: Implemented process-pool initializers to share heavyweight configuration and project context across workers, reducing per-file serialization overhead.
- **Deep QGIS Safety Audits**:
    - **Signal/Slot Leak Detection**: Automatically identifies signals connected in `initGui` that lack a corresponding disconnect in `unload`.
    - **UI-Blocking Heuristics**: Detects intensive loops and long-running operations that should be wrapped in `QgsTask` to prevent freezing the QGIS interface.
- **New CLI Visualization & Utilities**:
    - **`graph` Command**: Generates Mermaid dependency graphs and identifies circular imports visually.
    - **`serve` Command**: Built-in local web server to instantly view generated HTML analysis reports.
- **Enhanced I18n Heuristics**: Improved precision in translatable string detection, reducing false positives for non-user-facing strings.

### Changed
- **Modular Visitor Architecture**: Fully decoupled visitors into specialized components supporting both standalone and single-pass execution.
- **Improved Complexity Scoring**: Introduced density-based penalties for code with high decision-point concentrations.

### Fixed
- **Undefined Name Regressions**: Resolved several `F821` linting issues in CLI and engine layers.
- **Test Compatibility**: Implemented a hybrid traversal model to maintain 100% compatibility with the existing unit test suite.

## [1.6.0] - 2026-02-03

### Added
- **Official QGIS Repository Validation**: Implemented strict local checks to mirror the official repository bot:
    - **Package Size Enforcement**: Warning when the plugin ZIP exceeds the 20MB limit.
    - **Binary File Detection**: Proactive scanning and banning of `.exe`, `.dll`, `.so`, and other binaries.
    - **Folder structure validation**: Ensures the root folder matches the expected QGIS plugin format.
    - **Enhanced Metadata Validation**: Verification of mandatory fields and URL protocols in `metadata.txt`.
- **Focused Security Command**: New `security --deep` flag for intensive, multi-pass vulnerability audits.
- **Rules Documentation**: Added `list-rules` command to display the full catalog of implemented audit rules.

### Changed
- **CLI Architecture Refactor**: Re-implemented the command-line interface using the **Command Pattern** for better modularity and testability.
- **Visitor Modularization**: Split the monolithic `visitors.py` into a specialized package (`src/analyzer/visitors/`) with separate audit contexts.
- **Engine Optimization**: Significant performance improvements in file discovery and AST traversal logic.
- **Refined Auto-Fixing**: Improved `FixRegistry` and handler-based auto-reparations for QGIS legacy issues.

### Fixed
- **CLI Flag Consistency**: Standardized flags across all subcommands (`--report`, `--profile`, `--input`).
- **Path Handling**: Robust relative path resolution in terminal reports and JSON exports.

## [1.5.0] - 2026-02-01

### Added
- **Security Scanning Infrastructure**: Integrated AST-based auditing (`QGISSecurityVisitor`) and Regex/Entropy scanning (`SecretScanner`) to detect vulnerabilities:
    - `B102/B307`: Detects high-risk `exec()` and `eval()` calls.
    - `B602/B608`: Detects unsafe subprocess shell execution and potential SQL injection.
    - `HARDCODED_SECRET`: Advanced entropy-based detection of API keys, passwords, and tokens.
- **Dedicated Security CLI**: New `security` subcommand for focused, high-impact plugin audits with specialized terminal reporting.
- **Enhanced Version Reporting**: Added `--version` flag and a dedicated `version` subcommand.
- **Bilingual Command Guides**: Comprehensive GIS guides in both Spanish (`GUIA_COMANDOS.md`) and English (`COMMANDS_GUIDE.md`).
- **Antigravity Framework Standardization**: Modularized the agent system into `.agent/scripts/` for maximum portability.

### Changed
- **Documentation Reorganization**: Restructured the `docs/` directory into a professional hierarchy (`user_guide/`, `releases/`, `research/`, `development/`, `reports/`).
- **Project Structure**: Refactored `ProjectAnalyzer` to support multi-faceted scoring (Stability, Maintainability, Compliance, Security).

### Fixed
- **Single-File Discovery**: Fixed a bug where analyzing individual files (not directories) resulted in zero results.
- **Reporter Pathing**: Improved file path reporting in terminal summaries for single-file analysis.

## [1.4.0] - 2026-01-03

### Added
- **Type Checking**: Full integration with `mypy` and `qgis-stubs` for static type analysis and improved code reliability.
- **CLI Output Control**:
    - Default behavior is now **Screen-Only** (linter style), significantly cleaner for CI/CD.
    - Added `--report` (or `-r`) flag to explicitly generate HTML/Markdown reports.

## [1.2.0] - 2026-01-02

### Added
- **GitHub Action**: Native Composite Action (`action.yml`) for easy CI/CD integration.
- **Pre-commit Hook**: Native configuration (`.pre-commit-hooks.yaml`) for automated local checks.
- **PyPI Standards**: Improved project metadata (URLs, Classifiers) in `pyproject.toml`.

## [1.1.0] - 2026-01-02

### Added
- **Security & Safety Audit Suite**: Implemented advanced rules for detecting vulnerabilities and performance bottlenecks:
    - `UNSAFE_SUBPROCESS`: Detects dangerous command execution with `shell=True` or variable interpolation.
    - `BLOCKING_NETWORK_CALL`: Flags synchronous network requests in UI code to prevent freezing the QGIS interface.
- **GPL v3 Licensing**: Officially adopted the GNU General Public License v3 for the project.

### Fixed
- **Rule Message Accuracy**: Improved clarity and precision of audit rule messages.
- **Vulnerability Testing**: Added specialized unit tests for security-related rules.

## [1.0.0] - 2026-01-02

### Added
- **Professional `summary` CLI**: Integrated a high-performance terminal reporter (`qgis-analyzer summary`) with ANSI color support and granular filtering (`--by {total,modules,functions,classes}`).
- **Granular Complexity Heatmaps**: Terminal-based visibility into file and function complexity, identifying technical debt instantly.

### Improved
- **Core Excellence Standard**: Finalized the project-wide standardization of docstrings and type safety, achieving a professional baseline for all future development.
- **Reporting Architecture**: Refactored reporting layers to be fully modular, allowing for easy extension of terminal and file-based outputs.

## [0.9.0] - 2026-01-02

### Added
- **Standardized Project Style**: Applied Google-style docstrings and strict type hinting (>90% coverage) project-wide for enhanced maintainability and safety.
- **`summary` Command**: Integrated an enhanced terminal-based reporting tool to provide quick, colored insights into project quality.

### Improved
- **Structural Decomposition**: Decomposed the monolithic `utils.py` into specialized modules (`logging_utils`, `config_utils`, `path_utils`, `performance_utils`, `ast_utils`) and unified package facades.
- **Modernized Test Suite**: Standardized the entire `tests/` directory with consistent imports and Google-style documentation.

## [0.8.0] - 2026-01-02

### Added
- **Standardized Scoring System**: Implemented objective, industry-standard metrics for project evaluation.
    - **Maintainability Index (MI)**: Integrated the standard SEI formula for code health assessment.
    - **Pylint-Style Weighted Scoring**: Integrated Ruff findings with severity-based weighting (Errors: 5x, Others: 1x).
- **Official Scoring Documentation**: Added `docs/SCORING_STANDARDS.md` to formally define project rating criteria.

### Improved
- **High-Contrast UI**: Fixed "lost letters" issue in HTML report score cards by ensuring high contrast between text and background.
- **Reporting Labels**: Added explicit labels to score cards in the HTML summary for better scannability.
- **Structural Decomposition**: Decomposed the monolithic `utils.py` into specialized modules (`logging_utils`, `config_utils`, `path_utils`, `performance_utils`, `ast_utils`) and unified package facades.
- **Modernized Test Suite**: Standardized the entire `tests/` directory with consistent imports and Google-style documentation.

### Fixed
- **Contrast Legibility**: Resolved low-contrast text rendering in the project summary dashboard.

### Added
- **Dual Scoring System**: Introduced "Module Stability Score" (file-level) and "Code Maintainability Score" (function-level) for a more nuanced view of project health.
- **Maintainability Metrics**: Function-level complexity is now explicitly tracked and weighted in the overall quality report.

### Improved
- **Extreme Refactoring**: Successfully refactored all 8 high-complexity functions identified in the core engine, CLI, and reporting layers, reducing their individual cyclomatic complexity by up to 80%.
- **Zero High Complexity**: Achieved a 100% reduction in `HIGH_COMPLEXITY` violations (>15 CC) across the entire codebase.
- **Modular Reporting**: Refactored `reporters.py` into a modular assembly pipeline, making HTML and Markdown generation significantly more maintainable.
- **English Documentation**: Updated project metadata and descriptions to English to align with international standards.

### Fixed
- **Score Reporting**: Fixed "Score: N/A" issue in `parse_report.py` by correctly extracting metrics from nested JSON objects.

## [0.6.2] - 2026-01-02

### Added
- **Per-Function Complexity Metrics**: `project_context.json` now includes detailed complexity scores for each function object, enabling precise monitoring of refactoring efforts.
- **Automatic Complexity Warning**: New `HIGH_COMPLEXITY` rule in scanner that flags functions with Cyclomatic Complexity > 15.

### Improved
- **Structured Data Models**: Refactored `ModuleAnalysis` to store functions as rich objects instead of simple ID strings.

## [0.6.1] - 2025-12-31

### Added
- **Default Scrutiny Exclusions**: Added a robust set of default ignored patterns (`.venv`, `venv`, `__pycache__`, `.git`, `.github`, `build`, `dist`, etc.) that are now automatically excluded from all scanning phases (AST, binaries, package size).
- **Project Type Detection**: The engine now distinguishes between a `QGIS Plugin` and a `Generic Python Project`, tailoring scoring and validation logic accordingly.

### Improved
- **Multi-processing Engine**: Replaced sequential scanning with `ProcessPoolExecutor`, significantly reducing analysis time for large projects.
- **Real-time UX**: Added a CLI `ProgressTracker` with ETA and file counts.
- **Reporting Architecture**: Refactored `reporters.py` to handle different project types and improved the HTML report layout.

### Fixed
- **Ignore Logic Engine**:
  - Improved `.analyzerignore` pattern matching to support non-anchored directory patterns (e.g., `dist/` now matches at any depth).
  - Added support for anchored patterns (starting with `/`) for precise exclusion.
  - Resolved a regression where `scan_for_binaries` and `ResourceValidator` bypassed ignore rules, causing false positives in quality scores.

## [0.6.0] - 2025-12-31

### Added
- **Security Hardening**: Implemented SSRF protection for metadata URLs, XXE mitigation for XML parsing, and Path Traversal prevention for file operations.
- **SPATIAL_INDEX Rule**: New AST-based rule to detect missing spatial indexes in QGIS layers.

### Improved
- **Caching & Performance**: Integrated `LRUCache` for repeated file lookups and optimized AST traversals.
- **Professional Logging**: Replaced print statements with a structured logging system (`analyzer.log`).
- **Resilient Parsing**: Added a minimal TOML parser fallback for systems without `tomllib`.

### Fixed
- Syntax error in `scanner.py`.
  - Implemented security-focused unit tests covering SSRF and traversal scenarios.
- **Improved Scans**:
  - Refactored `SPATIAL_INDEX` as an AST-based rule for high-precision detection of unoptimized loops.

### Changed
- **Performance Optimization**:
  - Analysis pipeline now caches file content, reducing disk I/O significantly during multi-phase scanning.
  - Refined exception handling in CLI to provide specific feedback for file and validation errors.

## [0.5.1] - 2025-12-31

### Fixed
- **Consistency & Stability**:
  - Unified Rule IDs across AST and Regex engines (e.g., `UNPRECISE_LAYER`, `MANUAL_RESOURCE_PATH`).
  - Fixed undefined attribute `self.ignore_matcher` (renamed to `self.matcher`) in `ProjectAnalyzer`.
  - Corrected method call `ignore_matcher.is_ignored()` in package size calculator.
  - Fixed missing imports (`tempfile`, `shutil`, `ET`) in `fixer.py` and `semantic.py`.
  - Corrected `validate_metadata` path handling in `engine.py`.
- **CLI Improvements**:
  - Added `-p/--profile` support to `fix` command, allowing fixes to respect custom rule configurations.
- **Performance**:
  - Pre-compiled regex patterns in `scanner.py` for faster auditing.

### Changed
- **Refactoring**:
  - Consolidated plugin structure and metadata validation logic into `validators.py`.
  - Improved robustness of the minimal TOML parser for better numeric and string handling.
  - `analyze_module_worker` now consistently accepts and passes `rules_config` to workers.

## [0.5.0] - 2025-12-30

### Added
- **Deep Semantic Analysis** (Roadmap Point 1)
  - Dependency graph with circular import detection
  - Resource validation (Qt `.qrc` files)
  - Signal/Slot safety checks for missing slot methods
  - Module coupling metrics (fan-in/fan-out)
- **Interactive Auto-Fix Mode** (Roadmap Point 2)
  - `fix` command with dry-run mode by default
  - AST-based transformers for code corrections:
    - `GDALImportFixer`: `import gdal` → `from osgeo import gdal`
    - `LegacyImportFixer`: `PyQt4/PyQt5` → `qgis.PyQt`
    - `PrintToLogFixer`: `print()` → `QgsMessageLog.logMessage()`
    - `I18nFixer`: Wrap hardcoded strings in `self.tr()`
  - Safety features: git status check, interactive diff preview, confirmation prompts
  - Rule filtering with `--rules` flag
- **Repository Compliance Suite** (Roadmap Point 3)
  - Binary scanner: Detect prohibited `.exe`, `.dll`, `.so` files
  - Package size calculator with 20MB limit warning
  - URL validator for `metadata.txt` links (homepage, tracker, repository)
  - Integration into scoring system with penalties
- **Enhanced Configuration Profiles** (Roadmap Point 4)
  - Rule-level configuration in `pyproject.toml`
  - Custom severity levels: `error`, `warning`, `info`, `ignore`
  - Nested TOML section support: `[tool.qgis-analyzer.profiles.NAME.rules]`
  - Backward compatible (works without rules config)

### Changed
- Updated `load_profile_config()` to parse `rules` section
- Enhanced minimal TOML parser for nested sections
- `QGISASTVisitor` now accepts `rules_config` parameter
- Scoring system penalizes binaries (-50 pts) and size violations (-10 pts)

### Documentation
- Created `COMPETITIVE_ANALYSIS.md` comparing with flake8-qgis and pylint-plugin-utils
- Updated walkthrough artifacts for each feature

## [0.4.0] - 2025-12-29
### Changed
- **Zero Runtime Dependencies**: Removed all external runtime dependencies (`tomli`, `dominate`). The analyzer now uses a built-in minimal TOML generator and manual HTML reporting.
- **Migration to Unittest**: Refactored the entire test suite from `pytest` to the native `unittest` framework, removing `pytest` from the development stack.
- **Optimized Deployment**: Reduced project footprint by eliminating non-essential packages.

### Removed
- **Project Generator (`init`)**: Project generation capabilities were removed from the analyzer to focus strictly on static analysis. The code has been exported to `generator_export`.

## [0.3.1] - 2025-12-29
### Added
- **Professional Logging System**: Persistent logging to `analysis_results/analyzer.log` with detailed tracebacks for troubleshooting.
- **Resource Management**: Optimized concurrency (limited to 4 workers) and file size safety (skips files >500KB) to prevent system crashes on large projects.
- **Cache Optimization**: Added results cache to `IgnoreMatcher` for faster file scanning.

### Fixed
- **CLI Stability**: Resolved `NameError: pathlib` and improved top-level exception handling.
- **Audit Rule IDs**: Renamed `UNPRECISE_LAYER` to `UNPRECISE_LAYER_LOOKUP` and `MANUAL_PATH` to `MANUAL_RESOURCE_PATH` for clarity and test consistency.

## [0.3.0] - 2025-12-29
### Added
- **Ruff Integration**: Native execution of Ruff for Python standard linting.
- **AST Audit Engine**: Migration of critical rules to Abstract Syntax Tree (AST) for higher precision.
- **New QGIS Rules**: 
  - `QGIS_PROTECTED_MEMBER`: Detection of unstable protected imports (`qgis._core`, etc.).
  - `IFACE_AS_ARGUMENT`: Detection of `QgisInterface` passed as argument (standards QGS105).
  - `GDAL_DIRECT_IMPORT`: Warning for direct `gdal` imports instead of `osgeo.gdal`.
  - `MANDATORY_CLEANUP`: Validation of `unload()` presence when `initGui()` is used.
- **Advanced Profiles**: Configurable profiles (`default`, `release`) in `pyproject.toml` with strict modes.
- **HTML Reports**: Professional and visual report generation using `dominate`.
- **Boilerplate System (`init`)**: Project generation for Processing, GUI, and Map Tool plugins.
- **Template Safety**: Use of `.tmpl` extension for boilerplate files to avoid IDE syntax errors.

### Fixed
- **Stability**: Resolved `KeyError: complexity` crashes during syntax errors.
- **Reliability**: Restored missing system imports in utility modules.

## [0.2.0] - 2025-12-28
### Added
- Support for `.analyzerignore` files to exclude specific files and directories from analysis.
- Robust pattern matching using the native `fnmatch` module (no external dependencies).


### Added
- Initial project structure for QGIS Plugin Analyzer.
- Professional static analysis engine using Python AST and Regex.
- Compliance rules for QGIS standards (i18n, obsolete APIs, threading, etc.).
- Official repository standards validation (`metadata.txt`, `__init__.py`, `LICENSE`).
- Multi-process support for high-performance analysis.
- Markdown and JSON reporting system.
- Unit test suite for scanner and validation logic using `pytest`.
- Development dependency management with `uv`.

### Fixed
- Corrected scoring reporting bug where `qgis_score` appeared as 0 in `PROJECT_SUMMARY.md`.
- Refined `MANUAL_RESOURCE_PATH` regex for better detection of manual icon/UI paths.
- Fixed regex typo and lookahead logic in `scanner.py`.

## [0.0.1] - 2025-12-25
- Conceptual prototype, research, and comparative analysis.
