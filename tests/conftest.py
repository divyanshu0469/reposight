import os
import subprocess
from pathlib import Path

import pytest


DEFAULT_DATE = "2024-01-01T12:00:00+00:00"


def _git_env(date_iso=DEFAULT_DATE):
    env = os.environ.copy()
    env["GIT_AUTHOR_DATE"] = date_iso
    env["GIT_COMMITTER_DATE"] = date_iso
    env["GIT_AUTHOR_NAME"] = "Test"
    env["GIT_AUTHOR_EMAIL"] = "test@example.com"
    env["GIT_COMMITTER_NAME"] = "Test"
    env["GIT_COMMITTER_EMAIL"] = "test@example.com"
    return env


def _run_git(cwd, args, env=None, check=True):
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        env=env if env is not None else os.environ.copy(),
        capture_output=True,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            "git %s (cwd=%s) failed: %s" % (" ".join(args), cwd, result.stderr)
        )
    return result


def _git_init(repo):
    repo.mkdir(parents=True, exist_ok=True)
    _run_git(repo, ["init", "-q"])
    _run_git(repo, ["symbolic-ref", "HEAD", "refs/heads/main"])
    _run_git(repo, ["config", "user.email", "test@example.com"])
    _run_git(repo, ["config", "user.name", "Test"])
    _run_git(repo, ["config", "commit.gpgsign", "false"])


def _write_file(path, content):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        p.write_bytes(content)
    else:
        p.write_text(content, encoding="utf-8")


def _commit_files(repo, files, message="commit", date=DEFAULT_DATE):
    for f in files:
        _write_file(repo / f["path"], f["content"])
    env = _git_env(date)
    _run_git(repo, ["add", "-A"], env=env)
    _run_git(repo, ["commit", "-q", "-m", message, "--allow-empty"], env=env)


@pytest.fixture
def make_repo(tmp_path):
    counter = {"n": 0}

    def _factory(files=None, message="initial", date=DEFAULT_DATE):
        counter["n"] += 1
        repo = tmp_path / ("repo_%d" % counter["n"])
        _git_init(repo)
        if files:
            _commit_files(repo, files, message=message, date=date)
        return repo

    return _factory


@pytest.fixture
def add_commit():
    def _add(repo, files, message="commit", date=DEFAULT_DATE):
        _commit_files(repo, files, message=message, date=date)

    return _add


@pytest.fixture
def multi_commit_repo(tmp_path):
    repo = tmp_path / "multi_commit_repo"
    _git_init(repo)
    _commit_files(
        repo,
        [{"path": "a.py", "content": "a = 1\nb = 2\nc = 3\nd = 4\ne = 5\n"}],
        message="add a.py",
        date="2024-01-01T12:00:00+00:00",
    )
    _commit_files(
        repo,
        [{"path": "b.py", "content": "x = 1\ny = 2\nz = 3\n"}],
        message="add b.py",
        date="2024-01-02T12:00:00+00:00",
    )
    _commit_files(
        repo,
        [{
            "path": "a.py",
            "content": "a = 1\nb = 2\nc = 3\nd = 4\ne = 5\nf = 6\ng = 7\n",
        }],
        message="modify a.py",
        date="2024-01-03T12:00:00+00:00",
    )
    return repo


@pytest.fixture
def multi_lang_repo(tmp_path):
    repo = tmp_path / "multi_lang_repo"
    _git_init(repo)
    _commit_files(
        repo,
        [
            {"path": "src/foo.py", "content": "def foo():\n    return 1\n"},
            {"path": "src/foo.js", "content": "function foo() { return 1; }\n"},
            {
                "path": "src/foo.go",
                "content": "package main\nfunc Foo() int { return 1 }\n",
            },
            {
                "path": "src/Foo.java",
                "content": (
                    "public class Foo {\n"
                    "    public int bar() { return 1; }\n"
                    "}\n"
                ),
            },
            {"path": "src/foo.rs", "content": "fn foo() -> i32 { return 1; }\n"},
        ],
        message="multi-lang",
    )
    return repo


@pytest.fixture
def minimal_snapshot():
    block = {"files": 1, "code": 5, "comment": 2, "blank": 1, "total": 8}
    return {
        "repo_path": "/r",
        "commit": "a" * 40,
        "short_sha": "a" * 7,
        "timestamp": "2024-01-01T12:00:00Z",
        "languages": {"Python": dict(block)},
        "totals": dict(block),
        "complexity": {
            "function_count": 1,
            "average_cc": 1.0,
            "max_cc": 1,
            "top_functions": [
                {
                    "name": "foo",
                    "file": "foo.py",
                    "language": "Python",
                    "cc": 1,
                    "nloc": 1,
                    "start_line": 1,
                }
            ],
        },
    }


@pytest.fixture
def minimal_history():
    block = {"files": 1, "code": 5, "comment": 2, "blank": 1, "total": 8}
    return {
        "repo_path": "/r",
        "branch": "main",
        "limit": 50,
        "commit_count": 1,
        "commits": [
            {
                "commit": "a" * 40,
                "short_sha": "a" * 7,
                "timestamp": "2024-01-01T12:00:00Z",
                "author": "Test",
                "message": "init",
                "metrics": {
                    "totals": dict(block),
                    "languages": {"Python": dict(block)},
                    "complexity": {
                        "function_count": 1,
                        "average_cc": 1.0,
                        "max_cc": 1,
                    },
                },
            }
        ],
    }
