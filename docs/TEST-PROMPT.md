# Test Generation Prompt — Multi-Language Repository Metrics CLI

You are writing the pytest suite for the Multi-Language Repository
Metrics CLI specified in `PROMPT.md`. Read that file first; this
prompt augments it with testing requirements.

## Workspace

You MUST treat the current working directory as the project root. ALL
test files described in this prompt MUST be created under `./tests/`
relative to the current working directory.

You MUST read `PROMPT.md` to obtain the public API contract that tests
assert against.

You MUST NOT create, modify, or read any file outside `./tests/`. The
only filesystem changes you produce are new or overwritten files
beneath `./tests/`.

## Goal

Produce a `tests/` directory containing a deterministic pytest suite
that satisfies these properties:

1. **Fail-clean on a missing implementation.** When the `metrics`
   package is not present, every test MUST be reported by pytest as
   `FAILED`, NOT as `ERROR`. Any exception raised during fixture
   setup is reported as `ERROR`; only exceptions raised inside the
   test function body are reported as `FAILED`.

   **REQUIRED pattern — apply to every test file:**

   1. At MODULE scope, wrap the import:

      ```python
      try:
          import metrics
          _IMPORT_ERROR = None
      except ModuleNotFoundError as exc:
          metrics = None
          _IMPORT_ERROR = exc
      ```

   2. At the START of EVERY test function body, place a plain
      `assert` that raises `AssertionError` if the import failed:

      ```python
      def test_detect_language_python(tmp_path):
          assert _IMPORT_ERROR is None, (
              "metrics package failed to import: %r" % (_IMPORT_ERROR,)
          )
          # ... rest of test ...
      ```

   **FORBIDDEN patterns** — these all produce `ERROR` instead of
   `FAILED` because they raise during setup:

   - `pytest.importorskip("metrics")` — produces `SKIPPED`.
   - Autouse fixture that calls `pytest.fail()` or `assert` based on
     `_IMPORT_ERROR`.
   - Non-autouse fixture that calls `pytest.fail()` or `assert` based
     on `_IMPORT_ERROR` and is consumed by every test.

2. **Pass on a correct implementation.** When the `metrics` package
   from `PROMPT.md` is on `PYTHONPATH`, every test MUST pass.

3. **Black-box only.** Tests MUST interact with the codebase through
   the public API listed in `PROMPT.md`'s Expected Interface plus
   `python -m metrics` invocations via `subprocess.run`. Tests MUST
   NOT import private modules, MUST NOT grep source code, and MUST
   NOT patch internal helpers.

4. **Implementation-agnostic.** A different valid implementation
   honoring the same prompt MUST also pass these tests. Assert on
   returned values, JSON file contents, and exit codes only.

## Fixtures

Fixtures live in `tests/conftest.py`. The central fixture is
`make_repo(tmp_path)` — a callable that builds a tiny Git repository
on-the-fly inside `tmp_path` using `subprocess.run(["git", ...])`.

Requirements for `make_repo`:

- Accepts an optional list of file dicts:
  `[{"path": "src/foo.py", "content": "..."}, ...]`.
- Always sets `git config user.email "test@example.com"` and
  `git config user.name "Test"` per repo (do NOT rely on ambient
  global git config).
- Always sets the default branch to `main` via
  `git symbolic-ref HEAD refs/heads/main` after `git init`.
- For deterministic timestamps, sets `GIT_AUTHOR_DATE` and
  `GIT_COMMITTER_DATE` env vars per commit.
- Returns the absolute path to the repository directory.

A `multi_commit_repo(tmp_path)` fixture MUST construct a repository
with at least three commits, each adding or modifying a deterministic
set of source files, so history tests can assert ordering and limit
behavior.

A `multi_lang_repo(tmp_path)` fixture MUST construct a repository
containing one Python file, one JavaScript file, one Go file, one
Java file, and one Rust file so multi-language tests can exercise
the full Pygments-driven path.

DO NOT bundle pre-built `.git` directories. ZIP/UNZIP cycles can
corrupt Git internals.

## Test files

Place tests in these files under `tests/`:

- `tests/__init__.py` — empty, marks `tests` as a package.
- `tests/conftest.py` — fixtures described above.
- `tests/test_languages.py` — language detection tests.
- `tests/test_lines.py` — line counting tests.
- `tests/test_complexity.py` — complexity tests.
- `tests/test_snapshot.py` — snapshot analysis tests.
- `tests/test_history.py` — history walk tests.
- `tests/test_reporting.py` — Markdown rendering tests.
- `tests/test_cli.py` — CLI subprocess tests.

## Required tests (≥ 25)

Each test MUST be a top-level function in the listed file, named
exactly as below. Each MUST exercise the public API only.

### tests/test_languages.py

- `test_detect_language_python` — returns `"Python"` for `foo.py`.
- `test_detect_language_javascript` — returns `"JavaScript"` for
  `foo.js`.
- `test_detect_language_go` — returns `"Go"` for `foo.go`.
- `test_detect_language_java` — returns `"Java"` for `Foo.java`.
- `test_detect_language_rust` — returns `"Rust"` for `foo.rs`.
- `test_detect_language_unknown_extension_returns_none` — returns
  `None` for `foo.unknownext`.
- `test_detect_language_extensionless_returns_none` — returns `None`
  for `Makefile`.

### tests/test_lines.py

- `test_count_lines_python_basic` — fixture with code, comment, and
  blank lines. Asserts dict shape and values.
- `test_count_lines_python_docstring_treated_as_comment` — docstring
  counted as comment.
- `test_count_lines_javascript_block_comment` — block comment counted.
- `test_count_lines_handles_encoding_errors_silently` — binary
  content returns all zeros without raising.

### tests/test_complexity.py

- `test_complexity_python_simple_function` — `cc == 1`.
- `test_complexity_python_branchy_function` — `cc >= 5`.
- `test_complexity_javascript_function` — `cc >= 2`.
- `test_complexity_go_function` — `cc >= 2`.
- `test_complexity_java_function` — `cc >= 2`.
- `test_complexity_rust_function` — `cc >= 2`.

### tests/test_snapshot.py

- `test_analyze_snapshot_returns_strict_schema` — top-level keys
  present, complexity keys present, top_functions entries have
  required keys.
- `test_analyze_snapshot_language_breakdown` — fixture with one
  Python and one JS file, asserts per-language counts.
- `test_analyze_snapshot_top_functions_sorted_desc` — sorted by `cc`
  descending.
- `test_analyze_snapshot_top_functions_respects_top_param` — `top=2`
  limits results.
- `test_analyze_snapshot_at_specific_commit` — analyze at a known
  historical SHA; result reflects that commit.
- `test_analyze_snapshot_skips_default_excluded_dirs` — files under
  `node_modules/`, `__pycache__/`, dotfile dirs excluded.
- `test_analyze_snapshot_excludes_doc_files_by_default` — Markdown
  not counted.

### tests/test_history.py

- `test_walk_history_chronological_ascending` — oldest commit first.
- `test_walk_history_respects_limit` — fixture with 5 commits +
  `limit=3` returns 3 entries.
- `test_walk_history_per_commit_metrics_present` — totals,
  languages, complexity present; `top_functions` absent.
- `test_walk_history_excludes_other_langs_with_filter` —
  `langs=["python"]` excludes JS files.

### tests/test_reporting.py

- `test_render_markdown_contains_required_headings` — required
  heading lines and table headers present.

### tests/test_cli.py

- `test_cli_analyze_writes_snapshot_json` — exit 0, file exists,
  schema present.
- `test_cli_history_writes_history_json` — exit 0, file exists.
- `test_cli_report_writes_all_three_files` — all three output files
  present, Markdown contains heading.
- `test_cli_analyze_respects_max_file_size` — large file skipped via
  `--max-file-size` flag.

## Style and determinism rules

- Use `tmp_path` (pytest builtin) for any filesystem state. Never
  write outside of `tmp_path`.
- Use `subprocess.run(..., env=, cwd=, check=False)` so failures are
  inspected via `result.returncode`, not via raised exceptions
  during collection.
- Set `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE` to a deterministic
  ISO 8601 string per commit so `timestamp` assertions are stable.
- No randomness. No network. No sleeps.

## Output

Generate one file per filename listed in the test files section
above. Each file MUST be valid Python 3.10. Each test function MUST
be ≤ 30 lines, with assertions placed last. Helpers MUST live in
`tests/conftest.py`.
