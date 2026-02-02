"""
Security Tests - Ensure no RCE via deserialization
"""
import os
import sys
import base64
import pickle
import tempfile
import shutil
import json
from pathlib import Path
import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config_manager import ConfigManager, ConfigValidationError
from src import app as app_module


class MaliciousPayload:
    def __reduce__(self):
        import os
        return (os.system, ('echo PWNED > pwned.txt',))


@pytest.fixture(autouse=True)
def cleanup_pwned():
    if os.path.exists('pwned.txt'):
        os.remove('pwned.txt')
    yield
    if os.path.exists('pwned.txt'):
        os.remove('pwned.txt')


@pytest.fixture
def temp_manager():
    temp_dir = tempfile.mkdtemp()
    mgr = ConfigManager(temp_dir)
    try:
        yield mgr
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


class TestPickleDeserializationProtection:
    def test_pickle_deserialization_rejected(self, temp_manager):
        malicious_bytes = pickle.dumps(MaliciousPayload())
        with pytest.raises(ConfigValidationError):
            temp_manager.load_config_from_data(malicious_bytes)
        assert not os.path.exists('pwned.txt')

    def test_config_file_upload_rejected(self, temp_manager):
        malicious_bytes = pickle.dumps(MaliciousPayload())
        malicious_file = os.path.join(temp_manager.config_dir, 'malicious.config')
        with open(malicious_file, 'wb') as f:
            f.write(malicious_bytes)
        with pytest.raises(ConfigValidationError):
            temp_manager.import_config_file(malicious_file)
        assert not os.path.exists('pwned.txt')

    def test_random_bytes_rejected(self, temp_manager):
        random_bytes = b'not-json-\x80\x04'
        with pytest.raises(ConfigValidationError):
            temp_manager.load_config_from_data(random_bytes)

    def test_legitimate_config_still_works(self, temp_manager):
        legitimate_config = {
            'theme': 'monokai',
            'line_numbers': True,
            'font_size': 16
        }
        temp_manager.save_config('user', legitimate_config)
        loaded = temp_manager.load_config('user')
        assert loaded['theme'] == 'monokai'
        assert loaded['line_numbers'] is True
        assert loaded['font_size'] == 16


class TestApiProtections:
    @pytest.fixture
    def client(self, temp_manager):
        # Swap out the global config_manager for isolation
        app_module.config_manager = temp_manager
        return app_module.app.test_client()

    def test_api_endpoint_rejects_pickle_payload(self, client):
        malicious_bytes = pickle.dumps(MaliciousPayload())
        payload = base64.b64encode(malicious_bytes).decode()
        resp = client.post('/config/import', json={'config_data': payload})
        assert resp.status_code == 400
        assert not os.path.exists('pwned.txt')

    def test_api_accepts_json_config(self, client):
        config = {'theme': 'github', 'line_numbers': False, 'font_size': 12}
        resp = client.post('/config/import', json={'config': config})
        assert resp.status_code == 200
        body = resp.get_json()
        assert body['config']['theme'] == 'github'
        assert body['config']['line_numbers'] is False
        assert body['config']['font_size'] == 12

    def test_api_accepts_raw_json_bytes(self, client):
        config = {'theme': 'vim', 'font_size': 18}
        resp = client.post('/config/import', data=json.dumps(config), content_type='application/json')
        assert resp.status_code == 200
        body = resp.get_json()
        assert body['config']['theme'] == 'vim'
        assert body['config']['font_size'] == 18


class TestValidation:
    def test_invalid_type_rejected(self, temp_manager):
        bad_config = {'font_size': 'large'}
        with pytest.raises(ConfigValidationError):
            temp_manager.validate_config(bad_config)

    def test_unknown_key_rejected(self, temp_manager):
        bad_config = {'theme': 'monokai', 'extra': True}
        with pytest.raises(ConfigValidationError):
            temp_manager.validate_config(bad_config)

    def test_defaults_applied(self, temp_manager):
        partial = {'theme': 'colorful'}
        sanitized = temp_manager.validate_config(partial)
        assert sanitized['theme'] == 'colorful'
        assert sanitized['line_numbers'] is True
        assert sanitized['font_size'] == 14
