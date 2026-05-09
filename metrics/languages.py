import os
from typing import Optional

import pygments.lexers
import pygments.util


def detect_language(path: str) -> Optional[str]:
    name = os.path.basename(path)
    _, ext = os.path.splitext(name)
    if not ext:
        return None
    try:
        lexer = pygments.lexers.get_lexer_for_filename(path)
    except pygments.util.ClassNotFound:
        return None
    except Exception:
        return None
    return lexer.name
