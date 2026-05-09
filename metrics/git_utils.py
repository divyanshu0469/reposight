import os
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone


def _run(args, cwd, check=True):
    return subprocess.run(
        args,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=check,
    )


def is_git_repo(repo_path: str) -> bool:
    if not os.path.isdir(repo_path):
        return False
    try:
        _run(["git", "rev-parse", "--git-dir"], cwd=repo_path)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def head_sha(repo_path: str) -> str:
    return _run(["git", "rev-parse", "HEAD"], cwd=repo_path).stdout.strip()


def resolve_sha(repo_path: str, ref: str) -> str:
    return _run(["git", "rev-parse", ref], cwd=repo_path).stdout.strip()


def current_branch(repo_path: str) -> str:
    return _run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_path
    ).stdout.strip()


def list_commits(repo_path: str, branch: str) -> list:
    out = _run(
        ["git", "log", "--reverse", "--format=%H", branch], cwd=repo_path
    ).stdout
    return [line.strip() for line in out.splitlines() if line.strip()]


def commit_field(repo_path: str, sha: str, fmt: str) -> str:
    return _run(
        ["git", "show", "-s", f"--format={fmt}", sha], cwd=repo_path
    ).stdout.rstrip("\n")


def commit_timestamp_utc(repo_path: str, sha: str) -> str:
    raw = commit_field(repo_path, sha, "%cI")
    raw = raw.strip()
    if not raw:
        return ""
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return raw
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def worktree(repo_path: str, sha: str):
    base = tempfile.mkdtemp(prefix="metrics_wt_")
    target = os.path.join(base, "wt")
    added = False
    try:
        _run(["git", "worktree", "add", target, sha], cwd=repo_path)
        added = True
        yield target
    finally:
        if added:
            try:
                _run(
                    ["git", "worktree", "remove", "--force", target],
                    cwd=repo_path,
                    check=False,
                )
            except Exception:
                pass
        if os.path.isdir(base):
            shutil.rmtree(base, ignore_errors=True)
