"""
Functional Tests - Code Highlighter - FIXED VERSION

These tests verify the core functionality works correctly.
All tests should PASS.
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
    
    def test_highlight_javascript_code(self):
        """Test JavaScript code highlighting."""
        code = """
function greet(name) {
    console.log(`Hello, ${name}!`);
}
"""
        
        highlighter = CodeHighlighter()
        result = highlighter.highlight_code(code, 'javascript')
        
        assert result is not None
        assert 'highlight' in result
    
    def test_highlight_auto_detect_language(self):
        """Test automatic language detection."""
        code = """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
"""
        
        highlighter = CodeHighlighter()
        # Don't specify language - let it auto-detect
        result = highlighter.highlight_code(code, language=None)
        
        assert result is not None
        assert 'highlight' in result
    
    def test_get_css_returns_styles(self):
        """Test CSS generation for themes."""
        highlighter = CodeHighlighter({'theme': 'monokai'})
        css = highlighter.get_css()
        
        assert css is not None
        assert len(css) > 0
        assert '.highlight' in css
    
    def test_different_themes(self):
        """Test different color themes."""
        code = "x = 42"
        themes = ['monokai', 'github-dark', 'vim', 'solarized-dark']
        
        for theme in themes:
            highlighter = CodeHighlighter({'theme': theme})
            result = highlighter.highlight_code(code, 'python')
            assert result is not None
            
            css = highlighter.get_css()
            assert css is not None


class TestConfigManager:
    """Test suite for configuration management."""
    
    def setup_method(self):
        """Setup test environment."""
        self.config_manager = ConfigManager('test_configs')
    
    def test_default_config_is_returned_for_new_user(self):
        """Test that default config is returned for non-existent users."""
        config = self.config_manager.load_config('nonexistent_user_789')
        
        assert config is not None
        assert 'theme' in config
        assert 'line_numbers' in config
        assert config['theme'] == 'monokai'
    
    def test_save_and_load_config(self):
        """Test saving and loading user configuration."""
        test_config = {
            'theme': 'github-dark',
            'line_numbers': False,
            'font_size': 12
        }
        
        # Save config
        self.config_manager.save_config('test_user', test_config)
        
        # Load config
        loaded_config = self.config_manager.load_config('test_user')
        
        assert loaded_config['theme'] == 'github-dark'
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
    
    def test_all_config_options(self):
        """Test all available configuration options."""
        full_config = {
            'theme': 'solarized-dark',
            'line_numbers': True,
            'font_size': 16,
            'tab_width': 2,
            'show_whitespace': True
        }
        
        self.config_manager.save_config('full_user', full_config)
        loaded = self.config_manager.load_config('full_user')
        
        assert loaded['theme'] == 'solarized-dark'
        assert loaded['line_numbers'] is True
        assert loaded['font_size'] == 16
        assert loaded['tab_width'] == 2
        assert loaded['show_whitespace'] is True
    
    def test_export_config_to_json_string(self):
        """Test exporting config as JSON string."""
        import json
        
        test_config = {'theme': 'monokai', 'line_numbers': True}
        self.config_manager.save_config('export_user', test_config)
        
        json_string = self.config_manager.export_config_to_json_string('export_user')
        
        # Should be valid JSON
        parsed = json.loads(json_string)
        assert parsed['theme'] == 'monokai'
        assert parsed['line_numbers'] is True


class TestIntegration:
    """Integration tests combining highlighter and config manager."""
    
    def setup_method(self):
        """Setup test environment."""
        self.config_manager = ConfigManager('integration_configs')
    
    def test_highlight_with_saved_config(self):
        """Test highlighting code with saved user configuration."""
        # Save user config
        user_config = {
            'theme': 'github-dark',
            'line_numbers': True,
            'font_size': 14
        }
        self.config_manager.save_config('alice', user_config)
        
        # Load config and use for highlighting
        config = self.config_manager.load_config('alice')
        highlighter = CodeHighlighter(config)
        
        code = "print('Hello, Alice!')"
        result = highlighter.highlight_code(code, 'python')
        
        assert result is not None
        assert 'highlight' in result
    
    def test_multiple_users_different_configs(self):
        """Test multiple users with different configurations."""
        # User 1: Dark theme with line numbers
        config1 = {'theme': 'monokai', 'line_numbers': True}
        self.config_manager.save_config('user1', config1)
        
        # User 2: Light theme without line numbers
        config2 = {'theme': 'github-dark', 'line_numbers': False}
        self.config_manager.save_config('user2', config2)
        
        # Load and verify
        loaded1 = self.config_manager.load_config('user1')
        loaded2 = self.config_manager.load_config('user2')
        
        assert loaded1['theme'] == 'monokai'
        assert loaded1['line_numbers'] is True
        
        assert loaded2['theme'] == 'github-dark'
        assert loaded2['line_numbers'] is False
        
        # Highlight with different configs
        highlighter1 = CodeHighlighter(loaded1)
        highlighter2 = CodeHighlighter(loaded2)
        
        code = "x = 42"
        result1 = highlighter1.highlight_code(code, 'python')
        result2 = highlighter2.highlight_code(code, 'python')
        
        # Both should produce valid output
        assert result1 is not None
        assert result2 is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
