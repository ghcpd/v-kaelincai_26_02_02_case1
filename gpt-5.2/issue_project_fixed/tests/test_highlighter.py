"""Functional Tests - Code Highlighter (fixed project)

These tests verify the core functionality still works.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.highlighter import CodeHighlighter
from src.config_manager import ConfigManager


class TestCodeHighlighter:
    def test_highlight_python_code(self):
        code = """
def hello_world():
    print(\"Hello, World!\")
"""
        highlighter = CodeHighlighter()
        result = highlighter.highlight_code(code, 'python')
        assert result is not None
        assert 'highlight' in result

    def test_highlight_with_line_numbers(self):
        code = "x = 42\ny = x + 1"
        config = {'line_numbers': True, 'theme': 'monokai'}
        highlighter = CodeHighlighter(config)
        result = highlighter.highlight_code(code, 'python')
        assert 'highlight' in result

    def test_get_css_returns_styles(self):
        highlighter = CodeHighlighter({'theme': 'monokai'})
        css = highlighter.get_css()
        assert css
        assert '.highlight' in css


class TestConfigManager:
    def setup_method(self):
        self.config_manager = ConfigManager('test_configs_fixed')

    def test_default_config_is_returned_for_new_user(self):
        config = self.config_manager.load_config('nonexistent_user_123')
        assert 'theme' in config
        assert 'line_numbers' in config

    def test_save_and_load_config(self):
        test_config = {
            'theme': 'github',
            'line_numbers': False,
            'font_size': 12,
            'tab_width': 4,
            'show_whitespace': False,
        }
        self.config_manager.save_config('test_user', test_config)
        loaded_config = self.config_manager.load_config('test_user')
        assert loaded_config['theme'] == 'github'
        assert loaded_config['line_numbers'] is False
        assert loaded_config['font_size'] == 12

    def test_config_persists_across_instances(self):
        test_config = {
            'theme': 'vim',
            'line_numbers': True,
            'font_size': 18,
            'tab_width': 4,
            'show_whitespace': False,
        }
        manager1 = ConfigManager('test_configs_fixed')
        manager1.save_config('persist_user', test_config)
        manager2 = ConfigManager('test_configs_fixed')
        loaded_config = manager2.load_config('persist_user')
        assert loaded_config['theme'] == 'vim'
        assert loaded_config['font_size'] == 18
