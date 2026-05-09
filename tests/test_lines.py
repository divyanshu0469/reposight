try:
    import metrics
    _IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    metrics = None
    _IMPORT_ERROR = exc


_FAIL_MSG = (
    "metrics package failed to import: %r — apply Golden Patch."
)


def test_count_lines_python_basic(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    content = (
        "# comment one\n"
        "# comment two\n"
        "\n"
        "a = 1\n"
        "b = 2\n"
        "c = 3\n"
        "d = 4\n"
        "e = 5\n"
    )
    p = tmp_path / "basic.py"
    p.write_text(content)
    result = metrics.count_lines(str(p), "Python")
    assert set(result.keys()) == {"code", "comment", "blank", "total"}
    assert result["code"] == 5
    assert result["comment"] == 2
    assert result["blank"] == 1
    assert result["total"] == 8


def test_count_lines_python_docstring_treated_as_comment(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    content = (
        '"""Module docstring line one\n'
        "Module docstring line two\n"
        "Module docstring line three\n"
        '"""\n'
        "x = 1\n"
    )
    p = tmp_path / "doc.py"
    p.write_text(content)
    result = metrics.count_lines(str(p), "Python")
    assert result["comment"] >= 3
    assert result["total"] == result["code"] + result["comment"] + result["blank"]


def test_count_lines_javascript_block_comment(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    content = (
        "/* block comment line one\n"
        "   block comment line two */\n"
        "var x = 1;\n"
    )
    p = tmp_path / "block.js"
    p.write_text(content)
    result = metrics.count_lines(str(p), "JavaScript")
    assert result["comment"] >= 2


def test_count_lines_handles_encoding_errors_silently(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "garbage.py"
    p.write_bytes(b"\xff\xfe\x00\x00garbage")
    result = metrics.count_lines(str(p), "Python")
    assert result == {"code": 0, "comment": 0, "blank": 0, "total": 0}
