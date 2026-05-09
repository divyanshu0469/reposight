def _coverage_pct(totals: dict) -> float:
    code = int(totals.get("code", 0))
    comment = int(totals.get("comment", 0))
    denom = code + comment
    if denom <= 0:
        return 0.0
    return round(100.0 * comment / denom, 1)


def render_markdown(snapshot: dict, history: dict) -> str:
    lines: list = []
    lines.append("# Repo Metrics Report")
    lines.append("")
    lines.append(f"- **Repository:** `{snapshot.get('repo_path', '')}`")
    lines.append(f"- **Commit:** `{snapshot.get('short_sha', '')}` ({snapshot.get('commit', '')})")
    lines.append(f"- **Timestamp:** {snapshot.get('timestamp', '')}")
    lines.append("")

    lines.append("## Snapshot")
    lines.append("")

    lines.append("### Language Breakdown")
    lines.append("")
    lines.append("| Language | Files | Code | Comment | Blank | Total |")
    lines.append("|---|---|---|---|---|---|")
    languages = snapshot.get("languages", {}) or {}
    sum_files = sum_code = sum_comment = sum_blank = sum_total = 0
    for lang in sorted(languages.keys()):
        s = languages[lang]
        lines.append(
            f"| {lang} | {s['files']} | {s['code']} | {s['comment']} | {s['blank']} | {s['total']} |"
        )
        sum_files += s["files"]
        sum_code += s["code"]
        sum_comment += s["comment"]
        sum_blank += s["blank"]
        sum_total += s["total"]
    lines.append(
        f"| **Total** | {sum_files} | {sum_code} | {sum_comment} | {sum_blank} | {sum_total} |"
    )
    lines.append("")

    lines.append("### Comment Coverage")
    lines.append("")
    pct = _coverage_pct(snapshot.get("totals", {}))
    lines.append(f"Comment coverage: {pct}%")
    lines.append("")

    lines.append("### Complexity Summary")
    lines.append("")
    cx = snapshot.get("complexity", {}) or {}
    lines.append(f"- **Function count:** {cx.get('function_count', 0)}")
    lines.append(f"- **Average CC:** {cx.get('average_cc', 0.0)}")
    lines.append(f"- **Max CC:** {cx.get('max_cc', 0)}")
    lines.append("")

    lines.append("### Top Complex Functions")
    lines.append("")
    lines.append("| Function | File | Language | CC | NLOC | Line |")
    lines.append("|---|---|---|---|---|---|")
    for f in cx.get("top_functions", []) or []:
        lines.append(
            f"| {f['name']} | {f['file']} | {f['language']} | {f['cc']} | {f['nloc']} | {f['start_line']} |"
        )
    lines.append("")

    lines.append("## History")
    lines.append("")
    lines.append(f"- **Branch:** `{history.get('branch', '')}`")
    lines.append(f"- **Commits analyzed:** {history.get('commit_count', 0)}")
    lines.append("")

    lines.append("### Per-Commit Trend")
    lines.append("")
    lines.append("| # | Commit | Date | Files | Code | Avg CC | Max CC |")
    lines.append("|---|---|---|---|---|---|---|")
    commits = history.get("commits", []) or []
    for idx, c in enumerate(commits, start=1):
        m = c.get("metrics", {})
        t = m.get("totals", {})
        cc = m.get("complexity", {})
        lines.append(
            f"| {idx} | {c.get('short_sha', '')} | {c.get('timestamp', '')} | "
            f"{t.get('files', 0)} | {t.get('code', 0)} | "
            f"{cc.get('average_cc', 0.0)} | {cc.get('max_cc', 0)} |"
        )
    lines.append("")

    lines.append("### Evolution Summary")
    lines.append("")
    if not commits:
        lines.append("_No history data available._")
    else:
        first = commits[0]["metrics"]
        last = commits[-1]["metrics"]
        loc_growth = last["totals"]["code"] - first["totals"]["code"]
        file_growth = last["totals"]["files"] - first["totals"]["files"]
        cc_change = round(
            float(last["complexity"]["average_cc"])
            - float(first["complexity"]["average_cc"]),
            2,
        )
        cov_change = round(
            _coverage_pct(last["totals"]) - _coverage_pct(first["totals"]),
            1,
        )
        lines.append(f"- **LOC growth:** {loc_growth}")
        lines.append(f"- **File growth:** {file_growth}")
        lines.append(f"- **Avg CC change:** {cc_change}")
        lines.append(f"- **Comment coverage change:** {cov_change}%")
    lines.append("")

    return "\n".join(lines)
