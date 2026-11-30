# Agent Learning Memory (qgis-plugin-analyzer)

This file records technical lessons, user preferences, and solutions to complex problems.
It uses a structured format for efficient retrieval by the agent system.

**Memory Policy**: Lessons older than 90 days that are already reflected in a `SKILL.md`
are marked `[consolidated]` and will be pruned in the next review cycle.
See `.agent/memory/memory_policy.md` for the full policy.

---

## Lesson Log (YAML Structured)

```yaml
lessons:

  # --- ACTIVE LESSONS (< 90 days or not yet in a SKILL.md) ---
  - date: '2026-11-30'
    category: ARCHITECTURE
    topic: A new package can shadow an existing module
    lesson: >-
      Creating `src/analyzer/validators/` silently shadowed the existing
      `src/analyzer/validators.py`, breaking qgis_checks imports until the
      package was renamed to `docstrings/`. Python resolution prefers the
      package directory and mypy reports the missing attributes only later.
    action: >-
      Before creating a package, run `find src/analyzer -maxdepth 1 -name '<name>*'`
      and choose a non-colliding name; run mypy immediately after adding the package.
  - date: '2026-11-30'
    category: TOOLING
    topic: argparse BooleanOptionalAction with None enables profile precedence
    lesson: >-
      Using `BooleanOptionalAction` with `default=None` for docs flags lets the
      handler distinguish "not passed" from an explicit `--no-*`, so profile
      values can fill only the omitted options.
    action: >-
      Use `default=None` + BooleanOptionalAction for tri-state CLI flags that
      have profile defaults; resolve with a single CLI > profile > default helper.
  - date: '2026-11-30'
    category: TOOLING
    topic: Trust agent_metrics quality over a single local analyze run
    lesson: >-
      A direct self-analysis printed quality 53.7/53.8 while
      `scripts/sync_metrics.py` recorded 54.1/53.8 for the same tree; docs using
      the local number failed `metrics validate`. The metrics file is the source
      of truth for docs.
    action: >-
      After `sync_metrics.py`, read `agent_metrics.json` for the quality score
      and run `forge.py metrics validate` before editing release docs.
  - date: '2026-11-02'
    category: TOOLING
    topic: agent_metrics last_session is not refreshed by sync_metrics.py
    lesson: >-
      `agent_metrics.json` keeps two stores: `sessions[]`, which
      `scripts/sync_metrics.py` replaces for the current day, and `last_session`,
      which only `forge.py metrics close-session` rotates. The 2026-11-01 session
      ran sync_metrics but never rotated, so `/start-session` on 2026-11-02
      computed its delta against a stale 2026-10-26 record (283 tests, 54.0)
      instead of the live 313 tests / 53.5.
    action: >-
      Always finish with `forge.py metrics close-session --topic <topic>`; when
      `last_session.date` is older than the newest `sessions[]` entry, compute
      deltas from that entry and report the stale block instead of blaming code.
  - date: '2026-11-02'
    category: TOOLING
    topic: forge.py subcommands execute on unknown flags
    lesson: >-
      `forge.py metrics close-session --help` does not print help: the dispatcher
      passes `--help` through, finds no `--topic`, and performs the rotation.
      That run archived a spurious `2026-11-03 / session` entry before the real
      close, which had to be removed by hand.
    action: >-
      Never probe forge subcommands with `--help`; run the bare subcommand only
      when you intend the mutation, and diff `agent_metrics.json` afterwards.
  - date: '2026-11-02'
    category: TOOLING
    topic: forge close-session stamps the UTC date, not the local date
    lesson: >-
      `forge_metrics.rotate_session_history` uses
      `datetime.now(timezone.utc)`, so an evening session in a negative-UTC
      offset (21:00 EST) is recorded as the next day while
      `scripts/sync_metrics.py` (via `date.today()`) uses the local date. The two
      stores then disagree by one day.
    action: >-
      When closing after UTC midnight, normalize `last_session.date` to the local
      session date so it matches `sessions[]`, the session record and the log,
      and mention the mismatch in the session summary.
  - date: '2026-10-25'
    category: TESTING
    topic: Mocks hid two real third-party integration bugs
    lesson: >-
      Unit tests patched `importlib.util.find_spec` and `subprocess.run`, so they
      missed that `flake8-json` installs `flake8_json_reporter` (not `flake8_json`)
      and that `detect-secrets` scans its cwd rather than an absolute path. Both
      adapters silently returned zero findings until tested with the real `[portal]`
      extras.
    action: >-
      Before releasing optional-tool integrations, install the real extras and run
      an end-to-end probe (known finding, JSON parse, exit code); assert actual
      module names and subprocess cwd, not just mocked payloads.
  - date: '2026-10-25'
    category: AGENTIC_SYSTEM
    topic: Follow the repository release workflow, not a stale skill
    lesson: >-
      The project release skill described PyPI as manual, but `release.yml` creates
      a draft on tag push and publishes to PyPI when the GitHub release is published.
      Following the skill literally would have stopped before the actual pipeline.
    action: >-
      Inspect `.github/workflows/release.yml` at release time and follow the
      tag → draft → published → PyPI flow; verify the published version afterwards.
  - date: '2026-10-25'
    category: ARCHITECTURE
    topic: Ignore defaults need negation and post-filtering
    lesson: >-
      Excluding `docs/` and `tests/` by default only works if later `!pattern`
      entries can re-include them. External lint/security tools scan the tree
      themselves, so their findings also need filtering through the same matcher.
    action: >-
      Keep the ordered last-match-wins matcher, test defaults plus `!` re-inclusion,
      and route every external finding through the matcher before reporting.
  - date: '2026-10-19'
    category: AGENTIC_SYSTEM
    topic: Fetch framework tags before declaring a release missing
    lesson: 'Local submodule and upstream checkouts only know the tags they have
      fetched. v1.3.0/v1.4.x existed on the remote (and in sibling consumers) while
      this repository still reported v1.2.0 as the newest tag. The first analysis
      incorrectly concluded that no v1.3.0 tag existed.'
    action: 'Before any version analysis, run `git -C .agent fetch origin --tags`
      (or `git ls-remote --tags`) and compare the sibling submodule status; never
      infer availability from a stale local tag list.'
  - date: '2026-10-19'
    category: TOOLING
    topic: agentic-forge 1.4 project-command contract
    lesson: '`forge.py project <test|test-full|lint|format|type|bump>` reads the
      commands from `[project]` in forge.toml. Without those keys the commands exit
      2, and `strict_agent_system = true` is required by the framework test suite
      when mounted in a consumer project.'
    action: 'Keep `test_command`, `test_command_full`, `lint_command`,
      `format_command`, `type_command` and `strict_agent_system` in forge.toml in
      sync with the project runners; verify with `forge.py project test/lint/type`
      after any framework bump.'
  - date: '2026-10-19'
    category: TESTING
    topic: Framework tests are consumer-coupled
    lesson: 'The agentic-forge suite assumes a consuming project: it asserts the
      `project-context` overlay skill and `.agent-state/` metrics files, plus
      `strict_agent_system = true`. A standalone framework checkout therefore fails
      2 of 37 tests and its CI stays red even after the v1.4.2 mypy/TOML hotfix.'
    action: 'Run `pytest .agent/tests -q` in the project context (37 pass) and report
      the standalone-CI gap upstream; do not patch the submodule or add fake state
      just to make its own CI green.'
  - date: '2026-10-11'
    category: AGENTIC_SYSTEM
    topic: metrics validate scans framework scaffold against project truth
    lesson: 'forge.py metrics validate walks the whole .agent/ submodule (including
      scaffold/qgis domain packs and generic skills), so template values (the SecInterp
      workflow references CC 10 and 763 tests) are compared against this project
      ground truth (CC 15, 194 tests) and surface as violations. They are framework
      and domain-pack values, not stale analyzer metrics. Same pattern was documented
      in the sibling ai-context-core project.'
    action: 'Treat the 4 scaffold/generic-skill flags as known non-blocking false
      positives (see next_steps -> Known Issues). The real upstream fix is to exclude
      scaffold/ from ground-truth checks in agentic-forge, which has no newer release
      than v1.2.0 (the pinned tag). Do NOT patch the submodule or lower max_cc.'
  - date: '2026-10-10'
    category: ARCHITECTURE
    topic: Decorator-Registered Rules Silently Disabled by a Missing Import
    lesson: 'security_rules.py registered every Bandit check via a @security_check
      decorator, but nothing imported the module, so SecurityRegistry stayed empty
      and no AST security check ran. The analyzer reported a clean security score
      (100) while detecting nothing — a silent false negative inherited by
      qgis-plugin-manager. A registry populated purely by import side effects is
      fragile: it needs an explicit import trigger plus a "registry is non-empty"
      test.'
    action: 'Imported security_rules for its registration side effect at the end of
      security_checker.py; added tests/test_security_registry.py. Rule: any module
      whose sole purpose is decorator-based registration must have an eager import
      and a registration assertion test.'
  - date: '2026-10-10'
    category: TECHNICAL
    topic: Confirm "dead code" claims against tests before deleting
    lesson: 'A deep-analysis report flagged transformers.apply_transformation as dead
      (only apply_transformation_to_content used in production), but tests/test_fixer.py
      exercises it. Trusting the report would have broken a test and removed a
      supported wrapper.'
    action: 'Verify every deletion candidate with grep across src/ AND tests/ before
      removing it; keep symbols that tests depend on.'
  - date: '2026-09-14'
    category: TECHNICAL
    topic: PyQt5 Signal Subscript is a Name, not a String Constant
    lesson: 'QComboBox.activated[str] parses as Subscript(value=Attribute(activated),
      slice=Name("str")), not a string Constant. Regex or Constant-based detection
      misses it; flag any Subscript over .activated.'
    action: 'QtTransitionVisitor.visit_Subscript flags any Subscript whose value is
      an Attribute named "activated" (QT6_QCOMBOBOX_ACTIVATED).'
  - date: '2026-09-14'
    category: ARCHITECTURE
    topic: ruff target-version Bump Triggers Typing Modernization Cascade
    lesson: 'Raising ruff target-version to py311 activates UP006/UP035/UP045 across
      the whole codebase (~38 files: List->list, Dict->dict, Optional->X|None). It
      is a legitimate part of a Python-floor bump but must be treated as a
      release-scoped, mechanical change verified with ruff check --fix + mypy + tests.'
    action: 'Applied in Fase 3 (Python 3.11 bump); documented in CHANGELOG v1.14.0.'
  - date: '2026-09-14'
    category: TECHNICAL
    topic: Stale Cache Masquerades as a Metrics Bug
    lesson: 'A "0% type-hint coverage" symptom was stale cache, not a metrics-visitor
      bug. summary reads analysis_results/project_context.json without re-scanning.
      Diagnose by re-running analyze fresh before blaming the metric.'
    action: 'Added analyzed_at + project_path to the JSON and stale-cache detection
      in commands.py (summary now reports age + changed files).'
  - date: '2026-09-14'
    category: TECHNICAL
    topic: Stdout Purity for --json Output
    lesson: 'The CLI logger (console StreamHandler) and ProgressTracker both write
      to sys.stdout, polluting machine-readable --json output. Route the logger
      StreamHandler to stderr and gate ProgressTracker via a module-level flag.'
    action: 'Added _route_logs_to_stderr() and set_progress_quiet() in commands.py /
      performance_utils.py. Commit: 7a969ad.'
  - date: '2026-09-14'
    category: ARCHITECTURE
    topic: TOML Array Parsing vs Python Floor
    lesson: 'The minimal fallback TOML parser (_minimal_toml_load) only handles
      scalar key=value, so array-valued config (extra_ignore_calls) would be lost
      on Python <3.11. Prefer raising requires-python to 3.11 and using stdlib
      tomllib over extending the hand-rolled parser.'
    action: 'Decision recorded in implementation plan; Fase 3 will raise the floor
      to 3.11 and delete _minimal_toml_load.'
  - date: '2026-09-14'
    category: USER_PREFERENCE
    topic: Keep Existing Rule IDs for Back-Compat
    lesson: 'When replacing a heuristic with a precise implementation, keep the
      existing rule id (MISSING_I18N) instead of introducing a new one. New ids
      force touching hardcoded scope maps (engine.py, base.py), reporters and tests
      with no benefit.'
    action: 'Applied in the analyzer generalization plan: MISSING_I18N retained.'

  - date: '2026-05-25'
    category: RELEASE
    topic: Setuptools License Deprecation
    lesson: 'setuptools emits deprecation warnings for TOML table license format
      and License classifiers. pyproject.toml should use SPDX expression string
      (license = {text = "GPL-3.0-or-later"}) and remove the classifier entry.'
    action: 'Deferred to next session. Non-blocking for builds until 2027-Feb-18.'
  - date: '2026-05-25'
    category: AGENTIC_SYSTEM
    topic: I18n Visitor False Positives
    lesson: 'The I18nVisitor heuristic (is_translatable_string) creates the illusion
      that self.tr() is recognized, when in reality both self.tr() and
      QCoreApplication.translate() are equally flagged. Short Qt widget labels
      (OK, Cancel, Save) pass through the heuristic while longer descriptive
      strings used with QCoreApplication.translate() do not. The fix adds a
      dedicated I18N_WRAPPER_FUNCTIONS set and _in_i18n_wrapper state tracking.'
    action: 'Added I18N_WRAPPER_FUNCTIONS = {"tr", "translate"} to I18nVisitor.
      Commit: ddf12b7.'

  - date: '2026-05-25'
    category: AGENTIC_SYSTEM
    topic: Agentic System Gen 5→6 Upgrade
    lesson: 'The .agent/ system was at Gen 5 with stale active documents, no
      observability, and no runtime bridge. sec_interp (Gen 6→7) provides a
      clear upgrade path: workflows/index.md for CodeWhale adaptation,
      sync_metrics.py for automated metric extraction, 3-tier memory model,
      and architecture/IMPROVEMENT_PLAN.md for roadmap tracking.'
    action: 'Created architecture/, memory_policy.md, agent_metrics.json,
      workflows/index.md, audit-plugin workflow, i18n-standards skill,
      .agent/README.md. Reactivated task.md and next_steps.md.'

  - date: '2026-04-26'
    category: TECHNICAL
    topic: Scoring Engine AST Integration
    lesson: 'AST-based scoring engines must explicitly incorporate internal rule
      violations (e.g., QGIS compliance) into the maintainability index to
      avoid over-optimistic health scores.'
    action: 'Fixed in v1.13.0. Score corrected from 99.9 to ~77.0.'

  - date: '2026-04-26'
    category: TECHNICAL
    topic: Package Shadowing Resolution
    lesson: 'Renaming entry points like cli.py to main.py is necessary when a
      package shares the same name to resolve circular dependency false
      positives in semantic analysis.'
    action: 'Applied in v1.13.0.'

  - date: '2026-04-26'
    category: AGENTIC_SYSTEM
    topic: Agentic System Localization
    lesson: 'Standardizing the agentic system to English and generic Python
      lifecycle improves architectural clarity and simplifies release
      workflows across different runtime environments.'

  - date: '2026-04-05'
    category: TECHNICAL
    topic: Skill Sync Automation
    lesson: 'When upgrading agentic frameworks, use skill_sync.py to regenerate
      the dynamic triggers in AGENTS.md automatically.'

  - date: '2026-04-05'
    category: TECHNICAL
    topic: Ruff Type Hint Modernization
    lesson: 'Ruff --fix handles type hint deprecations proactively (List to
      list), validating PEP 585 compliance natively.'
```
