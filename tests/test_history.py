try:
    import metrics
    _IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    metrics = None
    _IMPORT_ERROR = exc


_FAIL_MSG = (
    "metrics package failed to import: %r — apply Golden Patch."
)


def test_walk_history_chronological_ascending(multi_commit_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    history = metrics.walk_history(str(multi_commit_repo))
    commits = history["commits"]
    assert len(commits) >= 3
    assert commits[0]["timestamp"] <= commits[-1]["timestamp"]


def test_walk_history_respects_limit(make_repo, add_commit):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    repo = make_repo(
        [{"path": "f1.py", "content": "a = 1\n"}],
        message="c1",
        date="2024-01-01T12:00:00+00:00",
    )
    for i in range(2, 6):
        add_commit(
            repo,
            [{"path": "f%d.py" % i, "content": "a = %d\n" % i}],
            message="c%d" % i,
            date="2024-01-0%dT12:00:00+00:00" % i,
        )
    history = metrics.walk_history(str(repo), limit=3)
    assert history["commit_count"] == 3
    assert len(history["commits"]) == 3


def test_walk_history_per_commit_metrics_present(multi_commit_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    history = metrics.walk_history(str(multi_commit_repo))
    for entry in history["commits"]:
        assert "metrics" in entry
        m = entry["metrics"]
        assert "totals" in m
        assert "languages" in m
        assert "complexity" in m
        assert "top_functions" not in m["complexity"]


def test_walk_history_excludes_other_langs_with_filter(make_repo, add_commit):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    repo = make_repo(
        [{"path": "a.py", "content": "x = 1\n"}],
        message="c1",
        date="2024-01-01T12:00:00+00:00",
    )
    add_commit(
        repo,
        [{"path": "a.js", "content": "var x = 1;\n"}],
        message="c2",
        date="2024-01-02T12:00:00+00:00",
    )
    history = metrics.walk_history(str(repo), langs=["python"])
    for entry in history["commits"]:
        assert set(entry["metrics"]["languages"].keys()) <= {"Python"}
