from pygount import SourceAnalysis


def count_lines(path: str, language: str) -> dict:
    try:
        sa = SourceAnalysis.from_file(
            path,
            "metrics_group",
            encoding="automatic",
            fallback_encoding="cp1252",
        )
        code = int(sa.code_count) + int(sa.string_count)
        comment = int(sa.documentation_count)
        blank = int(sa.empty_count)
        return {
            "code": code,
            "comment": comment,
            "blank": blank,
            "total": code + comment + blank,
        }
    except Exception:
        return {"code": 0, "comment": 0, "blank": 0, "total": 0}
