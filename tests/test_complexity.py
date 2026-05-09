try:
    import metrics
    _IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    metrics = None
    _IMPORT_ERROR = exc


_FAIL_MSG = (
    "metrics package failed to import: %r — apply Golden Patch."
)


def test_complexity_python_simple_function(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "simple.py"
    p.write_text("def foo():\n    return 1\n")
    funcs = metrics.complexity(str(p), "Python")
    assert len(funcs) == 1
    assert funcs[0]["cc"] == 1


def test_complexity_python_branchy_function(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "branchy.py"
    p.write_text(
        "def foo(a, b, c):\n"
        "    if a and b:\n"
        "        return 1\n"
        "    if c:\n"
        "        return 2\n"
        "    if a:\n"
        "        return 3\n"
        "    return 4\n"
    )
    funcs = metrics.complexity(str(p), "Python")
    assert funcs
    f = funcs[0]
    assert {"name", "cc", "nloc", "start_line"} <= set(f.keys())
    assert f["cc"] >= 5


def test_complexity_javascript_function(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "f.js"
    p.write_text(
        "function foo(a) {\n"
        "    if (a) {\n"
        "        return 1;\n"
        "    }\n"
        "    return 0;\n"
        "}\n"
    )
    funcs = metrics.complexity(str(p), "JavaScript")
    assert funcs
    assert funcs[0]["cc"] >= 2


def test_complexity_go_function(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "f.go"
    p.write_text(
        "package main\n"
        "func Foo(a int) int {\n"
        "    if a > 0 {\n"
        "        return 1\n"
        "    }\n"
        "    if a < 0 {\n"
        "        return -1\n"
        "    }\n"
        "    return 0\n"
        "}\n"
    )
    funcs = metrics.complexity(str(p), "Go")
    assert funcs
    assert funcs[0]["cc"] >= 2


def test_complexity_java_function(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "Foo.java"
    p.write_text(
        "public class Foo {\n"
        "    public int bar(int a) {\n"
        "        if (a > 0) return 1;\n"
        "        return 0;\n"
        "    }\n"
        "}\n"
    )
    funcs = metrics.complexity(str(p), "Java")
    assert funcs
    assert funcs[0]["cc"] >= 2


def test_complexity_rust_function(tmp_path):
    assert _IMPORT_ERROR is None, _FAIL_MSG % (_IMPORT_ERROR,)
    p = tmp_path / "f.rs"
    p.write_text(
        "fn foo(a: i32) -> i32 {\n"
        "    if a > 0 {\n"
        "        return 1;\n"
        "    }\n"
        "    return 0;\n"
        "}\n"
    )
    funcs = metrics.complexity(str(p), "Rust")
    assert funcs
    assert funcs[0]["cc"] >= 2
