import os
from typing import Iterable, List, Optional

from .git_utils import commit_field, current_branch, list_commits
from .snapshot import DEFAULT_MAX_FILE_SIZE, analyze_snapshot


def walk_history(
    repo_path: str,
    langs: Optional[List[str]] = None,
    limit: int = 50,
    *,
    max_file_size: int = DEFAULT_MAX_FILE_SIZE,
    extra_excludes: Optional[Iterable[str]] = None,
    include_docs: bool = False,
) -> dict:
    abs_repo = os.path.abspath(repo_path)
    branch = current_branch(abs_repo)
    all_shas = list_commits(abs_repo, branch)

    if limit <= 0:
        shas: list = []
    else:
        shas = all_shas[-limit:]

    extras = tuple(extra_excludes or ())
    commits = []
    for sha in shas:
        snap = analyze_snapshot(
            abs_repo,
            langs=langs,
            top=0,
            commit=sha,
            max_file_size=max_file_size,
            extra_excludes=extras,
            include_docs=include_docs,
        )
        author = commit_field(abs_repo, sha, "%an")
        message = commit_field(abs_repo, sha, "%s")
        commits.append({
            "commit": sha,
            "short_sha": sha[:7],
            "timestamp": snap["timestamp"],
            "author": author,
            "message": message,
            "metrics": {
                "totals": snap["totals"],
                "languages": snap["languages"],
                "complexity": {
                    "function_count": snap["complexity"]["function_count"],
                    "average_cc": snap["complexity"]["average_cc"],
                    "max_cc": snap["complexity"]["max_cc"],
                },
            },
        })

    return {
        "repo_path": abs_repo,
        "branch": branch,
        "limit": limit,
        "commit_count": len(commits),
        "commits": commits,
    }
