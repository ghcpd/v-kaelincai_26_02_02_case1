"""
Security Tests - FIXED VERSION

These tests verify that the pickle deserialization vulnerability has been fixed.
All tests should PASS, proving the application is secure.
"""

import pytest
import json
import os
import sys
import tempfile
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config_manager import ConfigManager


class MaliciousPayload:
    """
    Exploit class that would execute code if pickle was still used.
    
    This class is kept for testing purposes to ensure it can't be exploited.
    """
    def __reduce__(self):
        import os
        return (os.system, ('echo PWNED > pwned.txt',))


class TestPickleDeserializationFixed:
    """
    Test suite verifying the pickle vulnerability is FIXED.
    
    EXPECTED BEHAVIOR: All tests should PASS because:
    1. The application rejects pickle data
    2. Only JSON deserialization is used (safe)
    3. Malicious payloads cannot be executed
    4. No code execution during deserialization
    """
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(self.temp_dir)
        
        # Clean up any previous proof files
        if os.path.exists('pwned.txt'):
            os.remove('pwned.txt')
    
    def teardown_method(self):
        """Cleanup test environment."""
        # Clean up proof file if it exists (it shouldn't!)
        if os.path.exists('pwned.txt'):
            os.remove('pwned.txt')
    
    def test_pickle_data_is_rejected(self):
        """
        TEST 1: Verify that pickle data is rejected.
        
        This test should PASS - pickle data should not be accepted.
        """
        # Arrange: Create pickle payload (would be malicious if processed)
        import pickle
        malicious_config = MaliciousPayload()
        pickle_data = pickle.dumps(malicious_config)
        
        # Act & Assert: Pickle data should be rejected
        with pytest.raises(ValueError, match="Invalid JSON"):
            self.config_manager.load_config_from_data(pickle_data)
        
        # Verify no code was executed
        assert not os.path.exists('pwned.txt'), \
            "Code was executed! The vulnerability still exists!"
    
    def test_only_json_data_is_accepted(self):
        """
        TEST 2: Verify that only valid JSON is accepted.
        
        This test should PASS - only JSON should be accepted.
        """
        # Arrange: Create valid JSON config
        valid_config = {
            'theme': 'monokai',
            'line_numbers': True,
            'font_size': 16
        }
        json_data = json.dumps(valid_config).encode('utf-8')
        
        # Act: Load JSON data
        result = self.config_manager.load_config_from_data(json_data)
        
        # Assert: Config should be loaded correctly
        assert result['theme'] == 'monokai'
        assert result['line_numbers'] is True
        assert result['font_size'] == 16
        assert not os.path.exists('pwned.txt')
    
    def test_malformed_json_is_rejected(self):
        """
        TEST 3: Verify that malformed JSON is rejected.
        """
        # Arrange: Create invalid JSON
        bad_json = b'{"theme": monokai}'  # Missing quotes
        
        # Act & Assert: Should raise error
        with pytest.raises(ValueError, match="Invalid JSON"):
            self.config_manager.load_config_from_data(bad_json)
        
        assert not os.path.exists('pwned.txt')
    
    def test_config_file_upload_is_safe(self):
        """
        TEST 4: Verify that uploaded config files are safe.
        
        Only JSON files should be accepted, pickle files should be rejected.
        """
        # Arrange: Create a pickle file (simulating malicious upload)
        import pickle
        malicious_config = MaliciousPayload()
        malicious_file = os.path.join(self.temp_dir, 'malicious.pkl')
        
        with open(malicious_file, 'wb') as f:
            pickle.dump(malicious_config, f)
        
        # Act & Assert: Pickle file should be rejected
        with pytest.raises(ValueError, match="Invalid JSON"):
            self.config_manager.import_config_file(malicious_file)
        
        # Verify no code was executed
        assert not os.path.exists('pwned.txt'), \
            "Pickle file was processed! Vulnerability still exists!"
    
    def test_valid_json_file_upload_works(self):
        """
        TEST 5: Verify that valid JSON files are accepted.
        """
        # Arrange: Create valid JSON file
        valid_config = {
            'theme': 'github-dark',
            'line_numbers': False,
            'font_size': 12
        }
        json_file = os.path.join(self.temp_dir, 'config.json')
        
        with open(json_file, 'w') as f:
            json.dump(valid_config, f)
        
        # Act: Import JSON file
        result = self.config_manager.import_config_file(json_file)
        
        # Assert: Config should be loaded correctly
        assert result['theme'] == 'github-dark'
        assert result['line_numbers'] is False
        assert result['font_size'] == 12
        assert not os.path.exists('pwned.txt')
    
    def test_schema_validation_prevents_invalid_configs(self):
        """
        TEST 6: Verify that schema validation works.
        
        Invalid configurations should be rejected.
        """
        # Test 1: Invalid theme
        invalid_config = {
            'theme': 'malicious_theme_with_code',
            'line_numbers': True
        }
        json_data = json.dumps(invalid_config).encode('utf-8')
        
        with pytest.raises(ValueError, match="Invalid configuration"):
            self.config_manager.load_config_from_data(json_data)
        
        # Test 2: Invalid font size (too large)
        invalid_config2 = {
            'theme': 'monokai',
            'font_size': 999
        }
        json_data2 = json.dumps(invalid_config2).encode('utf-8')
        
        with pytest.raises(ValueError, match="Invalid configuration"):
            self.config_manager.load_config_from_data(json_data2)
        
        # Test 3: Additional properties not allowed
        invalid_config3 = {
            'theme': 'monokai',
            'malicious_code': '__import__("os").system("whoami")'
        }
        json_data3 = json.dumps(invalid_config3).encode('utf-8')
        
        with pytest.raises(ValueError, match="Invalid configuration"):
            self.config_manager.load_config_from_data(json_data3)
        
        assert not os.path.exists('pwned.txt')
    
    def test_large_payload_is_rejected(self):
        """
        TEST 7: Verify that oversized payloads are rejected (DoS protection).
        """
        # Arrange: Create very large JSON
        large_config = {
            'theme': 'monokai',
            'line_numbers': True
        }
        # Add padding to exceed size limit
        large_json = json.dumps(large_config) + ('x' * (1024 * 11))
        large_data = large_json.encode('utf-8')
        
        # Act & Assert: Should be rejected
        with pytest.raises(ValueError, match="too large"):
            self.config_manager.load_config_from_data(large_data)
    
    def test_path_traversal_is_prevented(self):
        """
        TEST 8: Verify that path traversal attacks are prevented.
        """
        # Arrange: Try to use malicious user_ids
        malicious_ids = [
            '../../../etc/passwd',
            '..\\..\\windows\\system32\\config\\sam',
            'user/../../secrets',
            'user/../admin'
        ]
        
        valid_config = {'theme': 'monokai', 'line_numbers': True}
        
        # Act & Assert: Malicious paths should be sanitized
        for user_id in malicious_ids:
            # Should not raise exception, but should sanitize
            safe_path = self.config_manager.save_config(user_id, valid_config)
            
            # Verify path doesn't contain traversal sequences
            assert '..' not in safe_path
            # Verify the path stays within config directory
            assert self.temp_dir in safe_path
            
            # Clean up
            if os.path.exists(safe_path):
                os.remove(safe_path)


class TestLegitimateConfigurationWorks:
    """
    Test suite verifying that legitimate configurations still work.
    """
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(self.temp_dir)
    
    def test_save_and_load_config(self):
        """Test saving and loading user configuration."""
        test_config = {
            'theme': 'github-dark',
            'line_numbers': False,
            'font_size': 12,
            'tab_width': 2,
            'show_whitespace': True
        }
        
        # Save config
        self.config_manager.save_config('test_user', test_config)
        
        # Load config
        loaded_config = self.config_manager.load_config('test_user')
        
        assert loaded_config['theme'] == 'github-dark'
        assert loaded_config['line_numbers'] is False
        assert loaded_config['font_size'] == 12
        assert loaded_config['tab_width'] == 2
        assert loaded_config['show_whitespace'] is True
    
    def test_default_config_is_returned_for_new_user(self):
        """Test that default config is returned for non-existent users."""
        config = self.config_manager.load_config('nonexistent_user_456')
        
        assert config is not None
        assert 'theme' in config
        assert 'line_numbers' in config
        assert config == self.config_manager.DEFAULT_CONFIG
    
    def test_partial_config_is_merged_with_defaults(self):
        """Test that partial configs are merged with defaults."""
        partial_config = {
            'theme': 'vim'
            # Other fields should use defaults
        }
        
        validated = self.config_manager._validate_config(partial_config)
        
        assert validated['theme'] == 'vim'
        assert 'line_numbers' in validated
        assert 'font_size' in validated
    
    def test_config_persists_across_instances(self):
        """Test that configs persist across manager instances."""
        test_config = {'theme': 'solarized-dark', 'font_size': 18}
        
        # Save with first instance
        manager1 = ConfigManager(self.temp_dir)
        manager1.save_config('persist_user', test_config)
        
        # Load with second instance
        manager2 = ConfigManager(self.temp_dir)
        loaded_config = manager2.load_config('persist_user')
        
        assert loaded_config['theme'] == 'solarized-dark'
        assert loaded_config['font_size'] == 18
    
    def test_json_files_are_human_readable(self):
        """Test that saved configs are human-readable JSON."""
        test_config = {'theme': 'monokai', 'line_numbers': True}
        
        config_path = self.config_manager.save_config('readable_user', test_config)
        
        # Read file as text
        with open(config_path, 'r') as f:
            content = f.read()
        
        # Should be valid JSON
        parsed = json.loads(content)
        assert parsed['theme'] == 'monokai'
        
        # Should be pretty-printed
        assert '\n' in content


class TestSecurityHardening:
    """
    Additional security tests for edge cases.
    """
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(self.temp_dir)
    
    def test_non_dict_config_is_rejected(self):
        """Test that non-dictionary configs are rejected."""
        # Test string
        with pytest.raises(ValueError, match="must be a dictionary"):
            self.config_manager._validate_config("not a dict")
        
        # Test list
        with pytest.raises(ValueError, match="must be a dictionary"):
            self.config_manager._validate_config([1, 2, 3])
    
    def test_empty_user_id_is_rejected(self):
        """Test that empty user_id is rejected."""
        with pytest.raises(ValueError, match="non-empty string"):
            self.config_manager._sanitize_user_id("")
        
        with pytest.raises(ValueError, match="non-empty string"):
            self.config_manager._sanitize_user_id(None)
    
    def test_special_characters_in_user_id_are_sanitized(self):
        """Test that special characters are removed from user_id."""
        dangerous_id = "user<script>alert('xss')</script>"
        safe_id = self.config_manager._sanitize_user_id(dangerous_id)
        
        assert '<' not in safe_id
        assert '>' not in safe_id
        assert 'script' in safe_id  # Letters are kept
        assert safe_id == 'userscriptalertxssscript'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
