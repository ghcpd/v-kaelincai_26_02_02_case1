"""
Functional Tests - Code Highlighter & Config Manager
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.highlighter import CodeHighlighter
from src.config_manager import ConfigManager, ConfigValidationError


class TestCodeHighlighter:
    """Test suite for code highlighting functionality."""

    def test_highlight_python_code(self):
        code = """
        def hello_world():
            print("Hello, World!")
        """
        highlighter = CodeHighlighter()
        result = highlighter.highlight_code(code, "python")
        assert result is not None
        assert "highlight" in result
        assert "hello_world" in result or "def" in result

    def test_highlight_with_line_numbers(self):
        code = "x = 42\ny = x + 1"
        config = {"line_numbers": True, "theme": "monokai"}
        highlighter = CodeHighlighter(config)
        result = highlighter.highlight_code(code, "python")
        assert "highlight" in result
        assert "table" in result  # linenos='table'

    def test_highlight_without_line_numbers(self):
        code = "x = 42"
        config = {"line_numbers": False}
        highlighter = CodeHighlighter(config)
        result = highlighter.highlight_code(code, "python")
        assert result is not None

    def test_get_css_returns_styles(self):
        highlighter = CodeHighlighter({"theme": "monokai"})
        css = highlighter.get_css()
        assert css is not None
        assert len(css) > 0
        assert ".highlight" in css


class TestConfigManager:
    """Test suite for configuration management."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_configs_")
        self.config_manager = ConfigManager(self.temp_dir)

    def teardown_method(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_default_config_is_returned_for_new_user(self):
        config = self.config_manager.load_config("nonexistent_user_123")
        assert config is not None
        assert "theme" in config
        assert "line_numbers" in config

    def test_save_and_load_config(self):
        test_config = {
            "theme": "monokai",
            "line_numbers": False,
            "font_size": 12,
            "tab_width": 4,
        }
        self.config_manager.save_config("test_user", test_config)
        loaded_config = self.config_manager.load_config("test_user")
        assert loaded_config["theme"] == "monokai"
        assert loaded_config["line_numbers"] is False
        assert loaded_config["font_size"] == 12

    def test_config_persists_across_instances(self):
        test_config = {"theme": "monokai", "font_size": 18, "tab_width": 4}
        manager1 = ConfigManager(self.temp_dir)
        manager1.save_config("persist_user", test_config)
        manager2 = ConfigManager(self.temp_dir)
        loaded_config = manager2.load_config("persist_user")
        assert loaded_config["theme"] == "monokai"
        assert loaded_config["font_size"] == 18

    def test_invalid_theme_rejected(self):
        with pytest.raises(ConfigValidationError):
            self.config_manager.validate_config({"theme": "nonexistent"})

    def test_invalid_types_rejected(self):
        with pytest.raises(ConfigValidationError):
            self.config_manager.validate_config({"line_numbers": "yes"})

    def test_extra_keys_rejected(self):
        with pytest.raises(ConfigValidationError):
            self.config_manager.validate_config({"unexpected": True})
