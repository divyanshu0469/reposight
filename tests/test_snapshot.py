import subprocess

try:
    import metrics
    _IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    metrics = None
    _IMPORT_ERROR = exc


_FAIL_MSG = (
    "metrics package failed to import: %r — apply Golden Patch."
)


_SIMPLE_PY = "def foo():\n    return 1\n"
_BRANCHY_PY = (
    "def f(a, b, c):\n"
    "    if a and b:\n        return 1\n"
    "    if c:\n        return 2\n"
    "    if a:\n        return 3\n"
    "    return 4\n"
)
_MEDIUM_PY = (
    "def g(a):\n"
    "    if a > 0:\n        return 1\n"
    "    if a < 0:\n        return -1\n"
    "    return 0\n"
)


def test_analyze_snapshot_returns_strict_schema(make_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    repo = make_repo([{"path": "f.py", "content": _SIMPLE_PY}])
    snap = metrics.analyze_snapshot(str(repo))
    for k in ["repo_path", "commit", "short_sha", "timestamp",
              "languages", "totals", "complexity"]:
        assert k in snap
    for k in ["function_count", "average_cc", "max_cc", "top_functions"]:
        assert k in snap["complexity"]
    assert snap["complexity"]["top_functions"]
    for entry in snap["complexity"]["top_functions"]:
        assert {"name", "file", "language", "cc", "nloc", "start_line"} <= set(entry.keys())


def test_analyze_snapshot_language_breakdown(make_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    repo = make_repo([
        {"path": "a.py", "content": "a = 1\nb = 2\nc = 3\nd = 4\ne = 5\n"},
        {"path": "a.js", "content": "var a = 1;\nvar b = 2;\nvar c = 3;\n"},
    ])
    snap = metrics.analyze_snapshot(str(repo))
    assert snap["languages"]["Python"]["files"] == 1
    assert snap["languages"]["JavaScript"]["files"] == 1
    assert snap["totals"]["files"] == 2


def test_analyze_snapshot_top_functions_sorted_desc(make_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    repo = make_repo([
        {"path": "simple.py", "content": _SIMPLE_PY},
        {"path": "medium.py", "content": _MEDIUM_PY},
        {"path": "branchy.py", "content": _BRANCHY_PY},
    ])
    snap = metrics.analyze_snapshot(str(repo))
    ccs = [e["cc"] for e in snap["complexity"]["top_functions"]]
    assert len(ccs) == 3
    assert ccs == sorted(ccs, reverse=True)


def test_analyze_snapshot_top_functions_respects_top_param(make_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    files = []
    for i in range(5):
        files.append({
            "path": "f%d.py" % i,
            "content": "def f%d(a):\n    if a:\n        return 1\n    return 0\n" % i,
        })
    repo = make_repo(files)
    snap = metrics.analyze_snapshot(str(repo), top=2)
    assert len(snap["complexity"]["top_functions"]) == 2


def test_analyze_snapshot_at_specific_commit(multi_commit_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    result = subprocess.run(
        ["git", "rev-list", "--reverse", "HEAD"],
        cwd=str(multi_commit_repo),
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0
    first_sha = result.stdout.strip().split("\n")[0]
    snap = metrics.analyze_snapshot(str(multi_commit_repo), commit=first_sha)
    assert snap["commit"] == first_sha
    assert snap["totals"]["files"] == 1
    assert "Python" in snap["languages"]


def test_analyze_snapshot_skips_default_excluded_dirs(make_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    repo = make_repo([
        {"path": "src/foo.py", "content": "x = 1\n"},
        {"path": "node_modules/pkg.py", "content": "x = 1\n"},
        {"path": "__pycache__/cache.py", "content": "x = 1\n"},
        {"path": ".vscode/settings.py", "content": "x = 1\n"},
    ])
    snap = metrics.analyze_snapshot(str(repo))
    assert snap["totals"]["files"] == 1


def test_analyze_snapshot_excludes_doc_files_by_default(make_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    repo = make_repo([
        {"path": "src/foo.py", "content": "x = 1\n"},
        {"path": "README.md", "content": "# Title\n\nbody\n"},
    ])
    snap = metrics.analyze_snapshot(str(repo))
    assert "Markdown" not in snap["languages"]
    assert snap["totals"]["files"] == 1
