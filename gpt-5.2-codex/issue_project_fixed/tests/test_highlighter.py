"""Functional tests for highlighting and configuration."""

from __future__ import annotations

from src.config_manager import ConfigManager
from src.highlighter import Highlighter


def test_highlight_returns_html() -> None:
    manager = ConfigManager()
    config = manager.validate_config({"language": "python"})
    highlighter = Highlighter()
    html = highlighter.highlight_code("print('hi')\n", "python", config)
    assert "<div" in html
    assert "print" in html


def test_config_round_trip() -> None:
    manager = ConfigManager()
    config = {
        "theme": "default",
        "language": "python",
        "line_numbers": False,
        "style": "default",
    }
    data = manager.save_config_to_data(config)
    loaded = manager.load_config_from_data(data)
    assert loaded == config
