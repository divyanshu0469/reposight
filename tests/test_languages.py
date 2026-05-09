try:
    import metrics
    _IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    metrics = None
    _IMPORT_ERROR = exc


_FAIL_MSG = (
    "metrics package failed to import: %r — apply Golden Patch."
)


def test_detect_language_python(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "foo.py"
    p.write_text("x = 1\n")
    assert metrics.detect_language(str(p)) == "Python"


def test_detect_language_javascript(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "foo.js"
    p.write_text("var x = 1;\n")
    assert metrics.detect_language(str(p)) == "JavaScript"


def test_detect_language_go(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "foo.go"
    p.write_text("package main\n")
    assert metrics.detect_language(str(p)) == "Go"


def test_detect_language_java(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "Foo.java"
    p.write_text("public class Foo {}\n")
    assert metrics.detect_language(str(p)) == "Java"


def test_detect_language_rust(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "foo.rs"
    p.write_text("fn main() {}\n")
    assert metrics.detect_language(str(p)) == "Rust"


def test_detect_language_unknown_extension_returns_none(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "foo.unknownext"
    p.write_text("data\n")
    assert metrics.detect_language(str(p)) is None


def test_detect_language_extensionless_returns_none(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "Makefile"
    p.write_text("all:\n\techo hi\n")
    assert metrics.detect_language(str(p)) is None
