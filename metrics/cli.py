import argparse
import json
import os
import sys
from typing import List, Optional

from .git_utils import is_git_repo
from .history import walk_history
from .reporting import render_markdown
from .snapshot import DEFAULT_MAX_FILE_SIZE, analyze_snapshot


def _add_common_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("repo")
    p.add_argument("--output", default=".")
    p.add_argument("--langs", default=None)
    p.add_argument("--include-docs", action="store_true")
    p.add_argument("--max-file-size", type=int, default=DEFAULT_MAX_FILE_SIZE)
    p.add_argument("--exclude", action="append", default=[])


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="metrics")
    sub = parser.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("analyze", help="Snapshot at HEAD or a given commit")
    _add_common_flags(a)
    a.add_argument("--commit", default=None)
    a.add_argument("--top", type=int, default=10)

    h = sub.add_parser("history", help="Walk Git history")
    _add_common_flags(h)
    h.add_argument("--limit", type=int, default=50)

    r = sub.add_parser("report", help="Snapshot + history + Markdown report")
    _add_common_flags(r)
    r.add_argument("--top", type=int, default=10)
    r.add_argument("--limit", type=int, default=50)

    return parser


def _parse_langs(raw: Optional[str]) -> Optional[List[str]]:
    if raw is None:
        return None
    parts = [p.strip() for p in raw.split(",")]
    parts = [p for p in parts if p]
    return parts if parts else None


def _validate_repo(repo: str) -> None:
    if not os.path.exists(repo):
        print(f"error: repository path does not exist: {repo}", file=sys.stderr)
        sys.exit(2)
    if not is_git_repo(repo):
        print(f"error: not a Git repository: {repo}", file=sys.stderr)
        sys.exit(2)


def _ensure_output(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _write_json(path: str, payload) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True, ensure_ascii=False)


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    _validate_repo(args.repo)
    _ensure_output(args.output)

    langs = _parse_langs(args.langs)
    extras = tuple(args.exclude or ())

    if args.cmd == "analyze":
        snap = analyze_snapshot(
            args.repo,
            langs=langs,
            top=args.top,
            commit=args.commit,
            max_file_size=args.max_file_size,
            extra_excludes=extras,
            include_docs=args.include_docs,
        )
        _write_json(os.path.join(args.output, "snapshot.json"), snap)
        return 0

    if args.cmd == "history":
        hist = walk_history(
            args.repo,
            langs=langs,
            limit=args.limit,
            max_file_size=args.max_file_size,
            extra_excludes=extras,
            include_docs=args.include_docs,
        )
        _write_json(os.path.join(args.output, "history.json"), hist)
        return 0

    if args.cmd == "report":
        snap = analyze_snapshot(
            args.repo,
            langs=langs,
            top=args.top,
            commit=None,
            max_file_size=args.max_file_size,
            extra_excludes=extras,
            include_docs=args.include_docs,
        )
        hist = walk_history(
            args.repo,
            langs=langs,
            limit=args.limit,
            max_file_size=args.max_file_size,
            extra_excludes=extras,
            include_docs=args.include_docs,
        )
        _write_json(os.path.join(args.output, "snapshot.json"), snap)
        _write_json(os.path.join(args.output, "history.json"), hist)
        report_path = os.path.join(args.output, "report.md")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(render_markdown(snap, hist))
        return 0

    parser.error(f"unknown subcommand: {args.cmd}")
    return 2
