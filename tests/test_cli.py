import json
import os
import subprocess
import sys
from pathlib import Path

try:
    import metrics
    _IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    metrics = None
    _IMPORT_ERROR = exc


_FAIL_MSG = (
    "metrics package failed to import: %r — apply Golden Patch."
)


def _project_root():
    return Path(metrics.__file__).resolve().parent.parent


def _cli_env():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(_project_root())
    return env


def _run_cli(args, env):
    return subprocess.run(
        [sys.executable, "-m", "metrics", *args],
        capture_output=True, text=True, check=False, env=env,
    )


def test_cli_analyze_writes_snapshot_json(tmp_path, make_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    repo = make_repo([{"path": "foo.py", "content": "x = 1\n"}])
    out = tmp_path / "out"
    result = _run_cli(["analyze", str(repo), "--output", str(out)], _cli_env())
    assert result.returncode == 0, result.stderr
    snap_path = out / "snapshot.json"
    assert snap_path.exists()
    data = json.loads(snap_path.read_text(encoding="utf-8"))
    for k in ["repo_path", "commit", "short_sha", "timestamp",
              "languages", "totals", "complexity"]:
        assert k in data


def test_cli_history_writes_history_json(tmp_path, multi_commit_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    out = tmp_path / "out"
    result = _run_cli(
        ["history", str(multi_commit_repo), "--output", str(out)], _cli_env()
    )
    assert result.returncode == 0, result.stderr
    hist_path = out / "history.json"
    assert hist_path.exists()
    data = json.loads(hist_path.read_text(encoding="utf-8"))
    assert isinstance(data["commits"], list)


def test_cli_report_writes_all_three_files(tmp_path, multi_commit_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    out = tmp_path / "out"
    result = _run_cli(
        ["report", str(multi_commit_repo), "--output", str(out)], _cli_env()
    )
    assert result.returncode == 0, result.stderr
    snap_path = out / "snapshot.json"
    hist_path = out / "history.json"
    report_path = out / "report.md"
    assert snap_path.exists()
    assert hist_path.exists()
    assert report_path.exists()
    assert "# Repo Metrics Report" in report_path.read_text(encoding="utf-8")


def test_cli_analyze_respects_max_file_size(tmp_path, make_repo):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    small = "x = 1\n"
    large = "y = 1\n" + ("# pad line\n" * 150000)
    repo = make_repo([
        {"path": "small.py", "content": small},
        {"path": "large.py", "content": large},
    ])
    out = tmp_path / "out"
    result = _run_cli(
        ["analyze", str(repo), "--output", str(out),
         "--max-file-size", "1048576"],
        _cli_env(),
    )
    assert result.returncode == 0, result.stderr
    data = json.loads((out / "snapshot.json").read_text(encoding="utf-8"))
    assert data["totals"]["files"] == 1
