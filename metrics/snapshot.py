import fnmatch
import os
from typing import Iterable, Iterator, List, Optional, Tuple

from .complexity import complexity
from .git_utils import commit_timestamp_utc, head_sha, resolve_sha, worktree
from .languages import detect_language
from .lines import count_lines

DOC_LEXERS = {
    "Markdown",
    "Text only",
    "Text",
    "JSON",
    "YAML",
    "TOML",
    "INI",
    "HTML",
    "XML",
    "CSS",
    "Sass",
    "SCSS",
    "LESS",
    "reStructuredText",
}

EXCLUDED_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    "target",
    "vendor",
}

DEFAULT_FILE_PATTERNS = {
    "*.min.js",
    "*.min.css",
    "*_pb2.py",
    "*.pb.go",
    "*.pyc",
    "*.so",
    "*.o",
}

DEFAULT_MAX_FILE_SIZE = 20 * 1024 * 1024


def _walk_files(
    root: str,
    *,
    langs: Optional[List[str]],
    include_docs: bool,
    max_file_size: int,
    extra_excludes: Iterable[str],
) -> Iterator[Tuple[str, str, str]]:
    patterns = set(DEFAULT_FILE_PATTERNS) | set(extra_excludes or ())
    requested = None
    if langs:
        requested = {x.lower() for x in langs}

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in EXCLUDED_DIRS and not d.startswith(".")
        ]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            if any(fnmatch.fnmatch(fn, pat) for pat in patterns):
                continue
            try:
                if os.path.getsize(full) > max_file_size:
                    continue
            except OSError:
                continue
            lang = detect_language(full)
            if lang is None:
                continue
            if not include_docs and lang in DOC_LEXERS:
                continue
            if requested is not None and lang.lower() not in requested:
                continue
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            yield full, rel, lang


def _empty_lang_stats() -> dict:
    return {"files": 0, "code": 0, "comment": 0, "blank": 0, "total": 0}


def _aggregate(scan_root, langs, top, max_file_size, extra_excludes, include_docs):
    languages: dict = {}
    funcs_all: list = []

    for full, rel, lang in _walk_files(
        scan_root,
        langs=langs,
        include_docs=include_docs,
        max_file_size=max_file_size,
        extra_excludes=extra_excludes,
    ):
        lines = count_lines(full, lang)
        bucket = languages.setdefault(lang, _empty_lang_stats())
        bucket["files"] += 1
        bucket["code"] += lines["code"]
        bucket["comment"] += lines["comment"]
        bucket["blank"] += lines["blank"]
        bucket["total"] += lines["total"]

        for f in complexity(full, lang):
            funcs_all.append({
                "name": f["name"],
                "file": rel,
                "language": lang,
                "cc": f["cc"],
                "nloc": f["nloc"],
                "start_line": f["start_line"],
            })

    totals = _empty_lang_stats()
    for stats in languages.values():
        for k in totals:
            totals[k] += stats[k]

    function_count = len(funcs_all)
    if function_count > 0:
        average_cc = round(
            sum(f["cc"] for f in funcs_all) / function_count, 2
        )
        max_cc = max(f["cc"] for f in funcs_all)
    else:
        average_cc = 0.0
        max_cc = 0

    sorted_funcs = sorted(
        funcs_all,
        key=lambda f: (-f["cc"], -f["nloc"], f["start_line"], f["name"]),
    )
    top_n = max(0, int(top))
    top_functions = sorted_funcs[:top_n]

    return {
        "languages": languages,
        "totals": totals,
        "complexity": {
            "function_count": function_count,
            "average_cc": average_cc,
            "max_cc": max_cc,
            "top_functions": top_functions,
        },
    }


def analyze_snapshot(
    repo_path: str,
    langs: Optional[List[str]] = None,
    top: int = 10,
    commit: Optional[str] = None,
    *,
    max_file_size: int = DEFAULT_MAX_FILE_SIZE,
    extra_excludes: Optional[Iterable[str]] = None,
    include_docs: bool = False,
) -> dict:
    abs_repo = os.path.abspath(repo_path)
    extras = tuple(extra_excludes or ())

    if commit:
        sha = resolve_sha(abs_repo, commit)
        with worktree(abs_repo, sha) as wt:
            agg = _aggregate(wt, langs, top, max_file_size, extras, include_docs)
    else:
        sha = head_sha(abs_repo)
        agg = _aggregate(abs_repo, langs, top, max_file_size, extras, include_docs)

    timestamp = commit_timestamp_utc(abs_repo, sha)

    return {
        "repo_path": abs_repo,
        "commit": sha,
        "short_sha": sha[:7],
        "timestamp": timestamp,
        "languages": agg["languages"],
        "totals": agg["totals"],
        "complexity": agg["complexity"],
    }
