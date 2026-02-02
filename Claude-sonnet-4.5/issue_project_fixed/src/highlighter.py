"""
Code Highlighter Module
Handles syntax highlighting using Pygments.

This module has no security issues and remains unchanged from the original.
"""

from pygments import highlight
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.formatters import HtmlFormatter
from typing import Dict, Any


class CodeHighlighter:
    """Provides code syntax highlighting functionality."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize highlighter with configuration.
        
        Args:
            config: Configuration dictionary with theme, line_numbers, etc.
        """
        self.config = config or {}
        self.theme = self.config.get('theme', 'monokai')
        self.line_numbers = self.config.get('line_numbers', True)
    
    def highlight_code(self, code: str, language: str = None) -> str:
        """
        Highlight code with syntax coloring.
        
        Args:
            code: Source code to highlight
            language: Programming language (auto-detect if None)
            
        Returns:
            HTML string with highlighted code
        """
        if language:
            lexer = get_lexer_by_name(language)
        else:
            lexer = guess_lexer(code)
        
        formatter = HtmlFormatter(
            style=self.theme,
            linenos='table' if self.line_numbers else False,
            cssclass='highlight'
        )
        
        return highlight(code, lexer, formatter)
    
    def get_css(self) -> str:
        """
        Get CSS styles for the current theme.
        
        Returns:
            CSS string
        """
        formatter = HtmlFormatter(style=self.theme)
        return formatter.get_style_defs('.highlight')
