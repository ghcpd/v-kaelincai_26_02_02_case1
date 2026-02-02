"""
Functional Tests - Code Highlighter

These tests verify the core functionality works correctly.
They should PASS.
"""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.highlighter import CodeHighlighter
from src.config_manager import ConfigManager


class TestCodeHighlighter:
    """Test suite for code highlighting functionality."""
    
    def test_highlight_python_code(self):
        """Test Python code highlighting."""
        code = """
def hello_world():
    print("Hello, World!")
"""
        
        highlighter = CodeHighlighter()
        result = highlighter.highlight_code(code, 'python')
        
        assert result is not None
        assert 'highlight' in result
        assert 'def' in result or 'hello_world' in result
    
    def test_highlight_with_line_numbers(self):
        """Test highlighting with line numbers enabled."""
        code = "x = 42\ny = x + 1"
        
        config = {'line_numbers': True, 'theme': 'monokai'}
        highlighter = CodeHighlighter(config)
        result = highlighter.highlight_code(code, 'python')
        
        assert 'highlight' in result
    
    def test_highlight_without_line_numbers(self):
        """Test highlighting without line numbers."""
        code = "x = 42"
        
        config = {'line_numbers': False}
        highlighter = CodeHighlighter(config)
        result = highlighter.highlight_code(code, 'python')
        
        assert result is not None
    
    def test_get_css_returns_styles(self):
        """Test CSS generation for themes."""
        highlighter = CodeHighlighter({'theme': 'monokai'})
        css = highlighter.get_css()
        
        assert css is not None
        assert len(css) > 0
        assert '.highlight' in css


class TestConfigManager:
    """Test suite for configuration management."""
    
    def setup_method(self):
        """Setup test environment."""
        self.config_manager = ConfigManager('test_configs')
    
    def test_default_config_is_returned_for_new_user(self):
        """Test that default config is returned for non-existent users."""
        config = self.config_manager.load_config('nonexistent_user_123')
        
        assert config is not None
        assert 'theme' in config
        assert 'line_numbers' in config
    
    def test_save_and_load_config(self):
        """Test saving and loading user configuration."""
        test_config = {
            'theme': 'github',
            'line_numbers': False,
            'font_size': 12
        }
        
        # Save config
        self.config_manager.save_config('test_user', test_config)
        
        # Load config
        loaded_config = self.config_manager.load_config('test_user')
        
        assert loaded_config['theme'] == 'github'
        assert loaded_config['line_numbers'] is False
        assert loaded_config['font_size'] == 12
    
    def test_config_persists_across_instances(self):
        """Test that configs persist across manager instances."""
        test_config = {'theme': 'vim', 'font_size': 18}
        
        # Save with first instance
        manager1 = ConfigManager('test_configs')
        manager1.save_config('persist_user', test_config)
        
        # Load with second instance
        manager2 = ConfigManager('test_configs')
        loaded_config = manager2.load_config('persist_user')
        
        assert loaded_config['theme'] == 'vim'
        assert loaded_config['font_size'] == 18


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
