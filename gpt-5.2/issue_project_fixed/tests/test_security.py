"""Security Tests - Fixed Version

Verifies that insecure deserialization (CWE-502) is mitigated.
"""

import base64
import json
import os
import pickle
import sys
import tempfile
from pathlib import Path

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.app import app
from src.config_manager import ConfigManager, ConfigValidationError


class MaliciousPayload:
    def __reduce__(self):
        import os
        return (os.system, ('echo PWNED > pwned.txt',))


class TestConfigManagerSecurity:
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(self.temp_dir)
        if os.path.exists('pwned.txt'):
            os.remove('pwned.txt')

    def teardown_method(self):
        if os.path.exists('pwned.txt'):
            os.remove('pwned.txt')

    def test_pickle_payload_is_rejected_and_not_executed(self):
        payload = pickle.dumps(MaliciousPayload())

        with pytest.raises(ConfigValidationError):
            self.config_manager.load_config_from_data(payload)

        assert not os.path.exists('pwned.txt')

    def test_uploaded_file_with_pickle_is_rejected(self):
        payload = pickle.dumps(MaliciousPayload())
        malicious_file = os.path.join(self.temp_dir, 'malicious.config')
        with open(malicious_file, 'wb') as f:
            f.write(payload)

        with pytest.raises(ConfigValidationError):
            self.config_manager.import_config_file(malicious_file)

        assert not os.path.exists('pwned.txt')

    def test_valid_json_config_still_works(self):
        good = {
            'theme': 'monokai',
            'line_numbers': True,
            'font_size': 16,
            'tab_width': 4,
            'show_whitespace': False,
        }
        self.config_manager.save_config('test_user', good)
        loaded = self.config_manager.load_config('test_user')
        assert loaded['theme'] == 'monokai'
        assert loaded['font_size'] == 16


class TestApiSecurity:
    def setup_method(self):
        if os.path.exists('pwned.txt'):
            os.remove('pwned.txt')
        app.config['TESTING'] = True
        self.client = app.test_client()

    def teardown_method(self):
        if os.path.exists('pwned.txt'):
            os.remove('pwned.txt')

    def test_config_import_rejects_pickle_base64(self):
        payload = pickle.dumps(MaliciousPayload())
        b64 = base64.b64encode(payload).decode('ascii')

        resp = self.client.post('/config/import', json={'config_data': b64})
        assert resp.status_code == 400
        assert not os.path.exists('pwned.txt')

    def test_config_import_accepts_json_base64(self):
        good = {
            'theme': 'github',
            'line_numbers': False,
            'font_size': 12,
            'tab_width': 4,
            'show_whitespace': False,
        }
        b64 = base64.b64encode(json.dumps(good).encode('utf-8')).decode('ascii')

        resp = self.client.post('/config/import', json={'config_data': b64})
        assert resp.status_code == 200
        body = resp.get_json()
        assert body['config']['theme'] == 'github'
        assert not os.path.exists('pwned.txt')
