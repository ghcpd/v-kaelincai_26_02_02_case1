"""Syntax highlighting utilities."""

from __future__ import annotations

from typing import Any, Dict

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.util import ClassNotFound


class Highlighter:
    """Provide HTML syntax highlighting using Pygments."""

    def highlight_code(self, code: str, language: str, config: Dict[str, Any]) -> str:
        if not isinstance(code, str) or not code:
            raise ValueError("Code must be a non-empty string.")

        if not isinstance(language, str) or not language:
            raise ValueError("Language must be a non-empty string.")

        style = config.get("style", "default")
        line_numbers = bool(config.get("line_numbers", True))

        try:
            lexer = get_lexer_by_name(language, stripall=False)
        except ClassNotFound:
            lexer = guess_lexer(code)

        formatter = HtmlFormatter(
            style=style,
            linenos="table" if line_numbers else False,
            full=False,
        )
        return highlight(code, lexer, formatter)
