import lizard


def complexity(path: str, language: str) -> list:
    try:
        info = lizard.analyze_file(path)
    except Exception:
        return []
    if info is None:
        return []
    funcs = getattr(info, "function_list", None)
    if not funcs:
        return []
    out = []
    for f in funcs:
        try:
            out.append({
                "name": f.name,
                "cc": int(f.cyclomatic_complexity),
                "nloc": int(f.nloc),
                "start_line": int(f.start_line),
            })
        except Exception:
            continue
    return out
