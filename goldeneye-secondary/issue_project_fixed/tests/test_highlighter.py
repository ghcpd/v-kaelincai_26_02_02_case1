"""
Functional Tests - Code Highlighter & Config Manager
"""

import sys
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.highlighter import CodeHighlighter  # noqa: E402
from src.config_manager import ConfigManager, DEFAULT_CONFIG, ConfigValidationError  # noqa: E402


class TestCodeHighlighter:
    """Test suite for code highlighting functionality."""

    def test_highlight_python_code(self):
        """Test Python code highlighting."""
        code = """

def hello_world():
    print("Hello, World!")
"""

        highlighter = CodeHighlighter()
        result = highlighter.highlight_code(code, "python")

        assert result is not None
        assert "highlight" in result
        assert "def" in result or "hello_world" in result

    def test_highlight_with_line_numbers(self):
        """Test highlighting with line numbers enabled."""
        code = "x = 42\ny = x + 1"

        config = {"line_numbers": True, "theme": DEFAULT_CONFIG["theme"]}
        highlighter = CodeHighlighter(config)
        result = highlighter.highlight_code(code, "python")

        assert "highlight" in result

    def test_highlight_without_line_numbers(self):
        """Test highlighting without line numbers."""
        code = "x = 42"

        config = {"line_numbers": False, "theme": DEFAULT_CONFIG["theme"]}
        highlighter = CodeHighlighter(config)
        result = highlighter.highlight_code(code, "python")

        assert result is not None

    def test_get_css_returns_styles(self):
        """Test CSS generation for themes."""
        highlighter = CodeHighlighter({"theme": DEFAULT_CONFIG["theme"]})
        css = highlighter.get_css()

        assert css is not None
        assert len(css) > 0
        assert ".highlight" in css


class TestConfigManager:
    """Test suite for configuration management."""

    def test_default_config_is_returned_for_new_user(self, tmp_path: Path):
        manager = ConfigManager(tmp_path)
        config = manager.load_config("nonexistent_user_123")

        assert config == DEFAULT_CONFIG

    def test_save_and_load_config(self, tmp_path: Path):
        manager = ConfigManager(tmp_path)
        test_config = {"theme": DEFAULT_CONFIG["theme"], "line_numbers": False, "font_size": 12}

        # Save config
        manager.save_config("test_user", test_config)
        # Load config
        loaded_config = manager.load_config("test_user")

        assert loaded_config["theme"] == test_config["theme"]
        assert loaded_config["line_numbers"] is False
        assert loaded_config["font_size"] == 12

    def test_config_persists_across_instances(self, tmp_path: Path):
        test_config = {"theme": DEFAULT_CONFIG["theme"], "font_size": 18}

        manager1 = ConfigManager(tmp_path)
        manager1.save_config("persist_user", test_config)

        manager2 = ConfigManager(tmp_path)
        loaded_config = manager2.load_config("persist_user")

        assert loaded_config["theme"] == test_config["theme"]
        assert loaded_config["font_size"] == 18

    def test_invalid_user_id_is_rejected(self, tmp_path: Path):
        manager = ConfigManager(tmp_path)
        with pytest.raises(Exception):
            manager.save_config("../evil", DEFAULT_CONFIG)

    def test_unknown_config_keys_rejected(self, tmp_path: Path):
        manager = ConfigManager(tmp_path)
        with pytest.raises(ConfigValidationError):
            manager.save_config("user", {"theme": DEFAULT_CONFIG["theme"], "unknown": True})

    def test_invalid_font_size_rejected(self, tmp_path: Path):
        manager = ConfigManager(tmp_path)
        with pytest.raises(ConfigValidationError):
            manager.save_config("user", {"font_size": 100})
