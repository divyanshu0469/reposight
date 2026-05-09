try:
    import metrics
    _IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    metrics = None
    _IMPORT_ERROR = exc


_FAIL_MSG = (
    "metrics package failed to import: %r — apply Golden Patch."
)


_REQUIRED_HEADINGS = [
    "# Repo Metrics Report",
    "## Snapshot",
    "### Language Breakdown",
    "### Comment Coverage",
    "### Complexity Summary",
    "### Top Complex Functions",
    "## History",
    "### Per-Commit Trend",
    "### Evolution Summary",
]

_REQUIRED_TABLE_HEADERS = [
    "| Language | Files | Code | Comment | Blank | Total |",
    "| Function | File | Language | CC | NLOC | Line |",
    "| # | Commit | Date | Files | Code | Avg CC | Max CC |",
]


def test_render_markdown_contains_required_headings(minimal_snapshot, minimal_history):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    md = metrics.render_markdown(minimal_snapshot, minimal_history)
    for heading in _REQUIRED_HEADINGS:
        assert heading in md
    for header in _REQUIRED_TABLE_HEADERS:
        assert header in md
