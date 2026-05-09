# Multi-Language Repository Metrics CLI

## Description

Build a Python 3.10 command-line tool that scans a software repository
containing multiple programming languages and reports objective metrics
about its size, comment coverage, language composition, and cyclomatic
complexity per function. The tool MUST also walk the Git history of the
repository, recompute the same metrics at each historical commit, and
emit time-series data showing how the metrics evolved over time.

The tool MUST run fully offline. No live API calls, no dataset
downloads at runtime. All third-party libraries MUST be installed at
build time via pip and bundled into the runtime environment.

The tool MUST detect the programming language of each source file using
the Pygments lexer registry. The tool MUST measure cyclomatic complexity
per function using the Lizard library. The tool MUST count code,
comment, and blank lines per file using the pygount library, which
itself uses Pygments lexers for accurate per-language tokenization.

The tool MUST emit two strict JSON files (`snapshot.json`,
`history.json`) and one human-readable Markdown file (`report.md`).
The JSON output schemas defined in this prompt MUST be followed exactly.

### Tech Stack

- Language: Python 3.10
- Required PyPI dependencies, pinned to exact versions:
  - `lizard==1.17.10`
  - `pygount==1.6.1`
  - `pytest==8.3.3` (test runner only)
- No other runtime dependencies. The Python standard library MUST cover
  all remaining work (`argparse`, `json`, `subprocess`, `pathlib`, `os`,
  `re`, `datetime`, `tempfile`, `shutil`, `fnmatch`).
- The system Git binary MUST be invoked exclusively via `subprocess`.
  The `gitpython` package MUST NOT be used.

## Current State

Empty repository with test files only.

## Required Implementation

### Language Detection

1. The function `detect_language(path)` MUST return the canonical
   Pygments lexer name for the file at `path` when Pygments recognizes
   the filename, and MUST return `None` otherwise.
2. The function MUST call `pygments.lexers.get_lexer_for_filename(path)`
   and MUST return the lexer's `.name` attribute.
3. The function MUST return `None` for any filename that has no
   extension. The function MUST NOT inspect file content. Shebang
   detection MUST NOT be implemented.
4. The function MUST return `None` for any filename whose extension is
   not registered in Pygments.
5. For ambiguous extensions (`.h`, `.m`, `.pl`, `.t`), the function
   MUST return whatever lexer Pygments selects by default. No manual
   disambiguation MUST be performed.

### File Inclusion Rules

6. A file is considered a code file and MUST contribute to metrics
   only when ALL of the following hold:
   - `detect_language(path)` returns a non-`None` value.
   - The detected lexer name is NOT in the doc/config exclusion set.
   - No ancestor directory in the repository-relative path is in the
     excluded directory set, AND no ancestor directory has a name
     beginning with `.`.
   - The basename does NOT match any pattern in the file pattern
     exclusion set.
   - The file size is less than or equal to the configured maximum
     file size (default 20,971,520 bytes = 20 MB).
7. The doc/config exclusion set (Pygments lexer names) MUST be
   exactly:
   `{"Markdown", "Text only", "Text", "JSON", "YAML", "TOML", "INI",
   "HTML", "XML", "CSS", "Sass", "SCSS", "LESS", "reStructuredText"}`.
8. The excluded directory set MUST be exactly:
   `{".git", "node_modules", "__pycache__", ".venv", "venv", "dist",
   "build", "target", "vendor"}`. In addition, ANY directory whose
   name begins with `.` MUST be excluded.
9. The file pattern exclusion set (matched against basename via
   `fnmatch.fnmatch`) MUST be exactly:
   `{"*.min.js", "*.min.css", "*_pb2.py", "*.pb.go", "*.pyc",
   "*.so", "*.o"}`.
10. When `--include-docs` is passed on the CLI, the doc/config
    exclusion set MUST NOT be applied for that invocation. All other
    exclusions MUST still apply.

### Line Counting

11. The function `count_lines(path, language)` MUST return a dict with
    exactly these four integer keys: `code`, `comment`, `blank`,
    `total`. The `language` parameter is accepted for API symmetry
    with `complexity` and MUST NOT be consumed by the implementation.
    Pygount detects the lexer from the filename internally.
12. The function MUST call
    `pygount.SourceAnalysis.from_file(path, "metrics_group", encoding="automatic", fallback_encoding="cp1252")`
    (the second positional argument is an arbitrary group label and
    has no semantic meaning) and map the resulting fields as follows:
    - `code = source_analysis.code_count + source_analysis.string_count`
    - `comment = source_analysis.documentation_count`
    - `blank = source_analysis.empty_count`
    - `total = code + comment + blank`
13. When pygount raises any exception during analysis (encoding error,
    binary file misidentified as source, lexer crash), the function
    MUST return `{"code": 0, "comment": 0, "blank": 0, "total": 0}`
    silently. No exception MUST propagate to the caller.

### Cyclomatic Complexity

14. The function `complexity(path, language)` MUST return a list of
    dicts, one per function in the file. The `language` parameter is
    accepted for API symmetry with `count_lines` and MUST NOT be
    consumed by the implementation. Lizard detects the language from
    the filename internally. Each dict MUST contain exactly these
    four keys with the listed types:
    - `name` (str) — function name as reported by Lizard
    - `cc` (int) — Lizard's `cyclomatic_complexity`
    - `nloc` (int) — Lizard's `nloc`
    - `start_line` (int) — Lizard's `start_line`
15. The function MUST call `lizard.analyze_file(path)` and iterate
    over the resulting `function_list`.
16. When `lizard.analyze_file` raises any exception, OR when the file
    cannot be analyzed by Lizard for the given language, the function
    MUST return `[]` silently.
17. The order of dicts in the returned list MUST match the order
    Lizard yields functions (file-source order).

### Snapshot Analysis

18. The function `analyze_snapshot(repo_path, langs=None, top=10, commit=None)`
    MUST return a dict matching the schema below exactly. The
    returned dict's `repo_path` field MUST be the result of
    `os.path.abspath(repo_path)`, regardless of whether `commit`
    was given. The `repo_path` field MUST NEVER be the path of any
    temporary worktree.
19. When `commit` is `None`, the analysis MUST be performed on the
    working tree at `repo_path`. The dict's `commit` field MUST be
    the SHA of HEAD as reported by `git rev-parse HEAD` run inside
    the original `repo_path`.
20. When `commit` is a non-empty string, the analyzer MUST create a
    temporary worktree of the repository at the given commit using
    `git worktree add <tempdir> <sha>`, run the snapshot analysis
    against that worktree, and remove the worktree with
    `git worktree remove --force <tempdir>` before returning.
21. When `langs` is `None`, every detected and non-excluded file MUST
    be counted. When `langs` is a list of strings, ONLY files whose
    detected lexer name (case-insensitive) matches one of the entries
    in `langs` MUST be counted. The string match MUST be done by
    lowercasing both the requested name and the lexer name.
22. The `complexity.top_functions` array MUST contain at most `top`
    entries, sorted by `cc` descending. Ties MUST be broken by `nloc`
    descending, then by `start_line` ascending, then by `name`
    ascending. Each entry MUST be: `{"name": str, "file": str,
    "language": str, "cc": int, "nloc": int, "start_line": int}`.
    The `file` value MUST be the repository-relative POSIX path to
    the file (use forward slashes regardless of host OS).
23. `complexity.average_cc` MUST be the arithmetic mean CC across all
    functions, rounded to two decimal places using Python's `round`,
    with a value of `0.0` when there are zero functions.
24. `complexity.max_cc` MUST be the maximum CC across all functions,
    or `0` when there are zero functions.
25. `complexity.function_count` MUST be the total number of functions
    found across all included files.
26. The `timestamp` field MUST be the commit timestamp in ISO 8601
    UTC form (`YYYY-MM-DDTHH:MM:SSZ`) obtained from
    `git show -s --format=%cI <sha>` and converted to UTC.
27. The `short_sha` field MUST be the first 7 characters of `commit`.

```json
{
  "repo_path": "<absolute string>",
  "commit": "<full 40-char SHA>",
  "short_sha": "<7-char SHA>",
  "timestamp": "<ISO 8601 UTC>",
  "languages": {
    "<LangName>": {
      "files": <int>,
      "code": <int>,
      "comment": <int>,
      "blank": <int>,
      "total": <int>
    }
  },
  "totals": {
    "files": <int>,
    "code": <int>,
    "comment": <int>,
    "blank": <int>,
    "total": <int>
  },
  "complexity": {
    "function_count": <int>,
    "average_cc": <float>,
    "max_cc": <int>,
    "top_functions": [
      {
        "name": "<str>",
        "file": "<repo-relative POSIX path>",
        "language": "<LangName>",
        "cc": <int>,
        "nloc": <int>,
        "start_line": <int>
      }
    ]
  }
}
```

### History Analysis

28. The function `walk_history(repo_path, langs=None, limit=50)` MUST
    return a dict matching the schema below exactly.
29. The list of commits MUST be obtained by running
    `git log --reverse --format=%H <branch>` against the repository's
    default branch (the branch HEAD points to), and the resulting
    list MUST be truncated by taking at most the LAST `limit` entries
    (most recent `limit` commits, in chronological ASCENDING order —
    oldest first within the truncated window).
30. For each commit in that ordered list, the analyzer MUST run the
    full snapshot analysis at that commit using a worktree (per
    requirement 20).
31. The `commits` array MUST contain one entry per analyzed commit.
    Each entry MUST contain exactly the keys: `commit`, `short_sha`,
    `timestamp`, `author`, `message`, `metrics`. The `metrics` value
    MUST contain exactly: `totals`, `languages`, `complexity`. The
    `complexity` value in history entries MUST contain exactly:
    `function_count`, `average_cc`, `max_cc`. The
    `top_functions` field MUST NOT appear in history entries.
32. `author` MUST be the commit author name from `git show -s
    --format=%an <sha>`. `message` MUST be the commit subject from
    `git show -s --format=%s <sha>`.
33. `branch` MUST be the branch name returned by
    `git rev-parse --abbrev-ref HEAD` run inside the ORIGINAL
    `repo_path`, not inside any temporary worktree. The
    `walk_history` implementation MUST resolve the branch name
    BEFORE creating any worktrees for per-commit analysis.
34. `commit_count` MUST equal `len(commits)`.
35. `limit` MUST equal the `limit` argument passed in.

```json
{
  "repo_path": "<absolute string>",
  "branch": "<str>",
  "limit": <int>,
  "commit_count": <int>,
  "commits": [
    {
      "commit": "<full 40-char SHA>",
      "short_sha": "<7-char SHA>",
      "timestamp": "<ISO 8601 UTC>",
      "author": "<str>",
      "message": "<str>",
      "metrics": {
        "totals": {
          "files": <int>,
          "code": <int>,
          "comment": <int>,
          "blank": <int>,
          "total": <int>
        },
        "languages": {
          "<LangName>": {
            "files": <int>,
            "code": <int>,
            "comment": <int>,
            "blank": <int>,
            "total": <int>
          }
        },
        "complexity": {
          "function_count": <int>,
          "average_cc": <float>,
          "max_cc": <int>
        }
      }
    }
  ]
}
```

### Markdown Report

36. The function `render_markdown(snapshot, history)` MUST return a
    string of GitHub-flavored Markdown.
37. The returned string MUST contain ALL of the following literal
    headings (line-leading `#`):
    - `# Repo Metrics Report`
    - `## Snapshot`
    - `### Language Breakdown`
    - `### Comment Coverage`
    - `### Complexity Summary`
    - `### Top Complex Functions`
    - `## History`
    - `### Per-Commit Trend`
    - `### Evolution Summary`
38. The Comment Coverage section MUST display the snapshot's comment
    coverage percentage rounded to one decimal place, computed as
    `100 * comment / (code + comment)` from `snapshot.totals`. When
    `code + comment == 0`, the percentage MUST be displayed as `0.0%`.
39. The Language Breakdown section MUST contain a Markdown table whose
    header row is exactly `| Language | Files | Code | Comment |
    Blank | Total |`. One data row per language MUST appear. A final
    `**Total**` row MUST appear with column-wise sums.
40. The Top Complex Functions section MUST contain a Markdown table
    whose header row is exactly `| Function | File | Language | CC |
    NLOC | Line |`. One row per entry in
    `snapshot.complexity.top_functions` MUST appear, in the same
    order.
41. The Per-Commit Trend section MUST contain a Markdown table whose
    header row is exactly `| # | Commit | Date | Files | Code | Avg
    CC | Max CC |`. One row per entry in `history.commits` MUST
    appear, in the same order, with `#` being a 1-based ordinal.
42. The Evolution Summary section MUST contain four `- **<label>:**`
    bullet lines: LOC growth, File growth, Avg CC change, Comment
    coverage change, computed by comparing `history.commits[0]` and
    `history.commits[-1]`. When `history.commits` is empty, this
    section MUST contain the single line `_No history data available._`.

### CLI

43. Invocation MUST be exactly `python -m metrics <subcommand>
    <args>`. The package MUST expose three subcommands:
    `analyze`, `history`, `report`.
44. The `analyze` subcommand MUST accept these flags and arguments:
    - positional `<repo>` (required)
    - `--commit <sha>` (optional, default HEAD)
    - `--output <dir>` (optional, default current directory)
    - `--top <int>` (optional, default 10)
    - `--langs <comma-list>` (optional, default unset). The CLI
      layer MUST split this value on `,`, strip whitespace from
      each piece, drop empty pieces, and pass the resulting list
      to `analyze_snapshot`.
    - `--include-docs` (optional flag, default false)
    - `--max-file-size <bytes>` (optional, default 20971520)
    - `--exclude <glob>` (optional, repeatable). Each occurrence
      ADDS one glob to the file pattern exclusion set defined in
      requirement 9; the default file pattern set MUST still apply.
    On success it MUST write `<output>/snapshot.json` and exit 0.
45. The `history` subcommand MUST accept the same flags as `analyze`
    EXCEPT it MUST NOT accept `--commit` or `--top`. It MUST accept
    `--limit <int>` (default 50). On success it MUST write
    `<output>/history.json` and exit 0.
46. The `report` subcommand MUST accept the union of `analyze` and
    `history` flags except `--commit`. On success it MUST write
    ALL THREE of `<output>/snapshot.json`, `<output>/history.json`,
    `<output>/report.md` and exit 0.
47. When `<repo>` does not exist or is not a Git repository, every
    subcommand MUST exit with a non-zero exit code and write a
    one-line error message to stderr.
48. When `<output>` does not exist, every subcommand MUST create it
    (and any missing parents) before writing.
49. JSON files MUST be written with UTF-8 encoding, sorted keys, and
    two-space indentation.

## Expected Interface

## Module API

### detect_language

- Path: `metrics/languages.py`
- Name: `metrics.detect_language`
- Type: Function
- Input: `path: str`
- Output: `Optional[str]` — Pygments canonical lexer name, or `None`
- Description: Returns the Pygments lexer name registered for the
  filename's extension, or `None` when no extension exists or
  Pygments raises `ClassNotFound`. Tests verify the function returns
  `"Python"` for a `.py` file, `"JavaScript"` for a `.js` file, the
  expected names for Go/Java/Rust source files, and `None` for an
  unknown extension or an extensionless filename.

### count_lines

- Path: `metrics/lines.py`
- Name: `metrics.count_lines`
- Type: Function
- Input: `path: str`, `language: str`
- Output: `dict` — `{"code": int, "comment": int, "blank": int, "total": int}`
- Description: Counts code, comment, and blank lines using pygount.
  Returns all zeros silently on any exception (including encoding
  errors and binary files). Tests verify line counts for known
  Python and JavaScript fixture files, including correct treatment
  of Python docstrings as comments and JS block comments.

### complexity

- Path: `metrics/complexity.py`
- Name: `metrics.complexity`
- Type: Function
- Input: `path: str`, `language: str`
- Output: `list[dict]` — each dict
  `{"name": str, "cc": int, "nloc": int, "start_line": int}`
- Description: Returns one entry per function via `lizard.analyze_file`.
  Returns `[]` silently on any error. Tests verify CC values for
  known branchy fixture functions and confirm the dict shape.

### analyze_snapshot

- Path: `metrics/snapshot.py`
- Name: `metrics.analyze_snapshot`
- Type: Function
- Input: `repo_path: str`, `langs: Optional[list[str]] = None`,
  `top: int = 10`, `commit: Optional[str] = None`
- Output: `dict` — schema as defined in requirement 18 above.
- Description: Walks the repository (working tree or given commit's
  worktree), applies all exclusion rules from requirements 6–10,
  aggregates per-language totals, computes complexity stats, and
  returns the strict snapshot dict. Tests verify schema shape,
  language breakdown counts, top_functions ordering, top truncation,
  per-commit analysis matching a known historical commit, default
  exclusion of `node_modules` / `__pycache__` / `.git` / dotfile
  dirs, and `--max-file-size` enforcement.

### walk_history

- Path: `metrics/history.py`
- Name: `metrics.walk_history`
- Type: Function
- Input: `repo_path: str`, `langs: Optional[list[str]] = None`,
  `limit: int = 50`
- Output: `dict` — schema as defined in requirement 28 above.
- Description: Lists commits on the default branch, truncates to the
  most recent `limit` (chronological ascending), runs
  `analyze_snapshot` at each commit, and returns the strict history
  dict. Tests verify chronological ordering, limit truncation,
  per-commit metrics presence, and the langs filter.

### render_markdown

- Path: `metrics/reporting.py`
- Name: `metrics.render_markdown`
- Type: Function
- Input: `snapshot: dict`, `history: dict`
- Output: `str` — Markdown text
- Description: Builds the human-readable Markdown report per
  requirements 36–42. Tests verify presence of all required headings
  and the Markdown table header rows.

## CLI Surface

### python -m metrics analyze

- Path: `metrics/cli.py` (entry: `metrics/__main__.py`)
- Name: `python -m metrics analyze`
- Type: CLI command
- Input: positional `<repo>`, optional flags
  `--commit <sha>`, `--output <dir>`, `--top <int>`,
  `--langs <comma-list>`, `--include-docs`,
  `--max-file-size <bytes>`, `--exclude <glob>` (repeatable).
- Output: writes `<output>/snapshot.json`, exits 0 on success;
  non-zero on bad input.
- Description: Runs `analyze_snapshot` and writes the strict JSON to
  disk. Tests assert the file exists and validates against the
  documented schema after a `python -m metrics analyze <fixture>`
  invocation.

### python -m metrics history

- Path: `metrics/cli.py`
- Name: `python -m metrics history`
- Type: CLI command
- Input: positional `<repo>`, optional flags
  `--limit <int>` (default 50), `--output <dir>`,
  `--langs <comma-list>`, `--include-docs`,
  `--max-file-size <bytes>`, `--exclude <glob>`.
- Output: writes `<output>/history.json`, exits 0 on success.
- Description: Runs `walk_history` and writes the strict JSON to
  disk. Tests assert the file exists and contains a `commits` list
  with the expected length.

### python -m metrics report

- Path: `metrics/cli.py`
- Name: `python -m metrics report`
- Type: CLI command
- Input: positional `<repo>`, optional flags
  `--limit <int>`, `--output <dir>`, `--top <int>`,
  `--langs <comma-list>`, `--include-docs`,
  `--max-file-size <bytes>`, `--exclude <glob>`.
- Output: writes ALL THREE of `<output>/snapshot.json`,
  `<output>/history.json`, `<output>/report.md`, exits 0.
- Description: Runs both snapshot and history, renders Markdown.
  Tests assert all three files exist and `report.md` contains the
  required heading lines.

## Deliverables / Acceptance Criteria

1. The repository MUST contain a top-level Python package directory
   `metrics/` with the following modules:
   `__init__.py`, `__main__.py`, `cli.py`, `languages.py`,
   `lines.py`, `complexity.py`, `snapshot.py`, `history.py`,
   `reporting.py`, `git_utils.py`. The `__init__.py` MUST re-export
   `detect_language`, `count_lines`, `complexity`,
   `analyze_snapshot`, `walk_history`, `render_markdown`.
2. The repository MUST contain a top-level `pyproject.toml` listing
   the three pinned dependencies.
3. The repository MUST contain a top-level `README.md` that documents
   how to install dependencies and how to invoke each subcommand.
4. The package MUST be importable as `metrics` when the project root
   is on `PYTHONPATH`.
5. All three CLI subcommands MUST run end-to-end against any
   non-empty Git repository and produce valid JSON.
6. The accompanying test suite MUST pass when invoked with `pytest`
   and the project root is on `PYTHONPATH`.
7. The codebase MUST NOT make any network calls at runtime. The
   codebase MUST NOT import `gitpython`, `requests`, `urllib`,
   `httpx`, or any HTTP/network library.
