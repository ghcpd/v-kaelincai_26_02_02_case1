"""
Security Tests - Pickle Deserialization Mitigation

These tests ensure that insecure deserialization vectors are blocked and
no arbitrary code execution occurs when handling untrusted configuration data.
"""

import os
import pickle
import sys
import tempfile
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config_manager import (
    ConfigManager,
    ConfigValidationError,
    ConfigSerializationError,
    UnsupportedSerializationFormat,
)
from src import app as app_module


class MaliciousPayload:
    """
    Exploit class that would execute code during pickle deserialization if untrusted
    data were unpickled. Our secure code must reject this payload outright.
    """

    def __reduce__(self):
        import os

        return (os.system, ("echo PWNED > pwned.txt",))


class ReverseShellPayload:
    """Simulated reverse shell payload used to test file import handling."""

    def __reduce__(self):
        import os

        return (os.system, ("echo 'Reverse shell payload executed' > pwned.txt",))


class FileReadPayload:
    """Payload that would read sensitive files in a vulnerable scenario."""

    def __reduce__(self):
        import os

        return (os.system, ("echo 'Sensitive file accessed' > pwned.txt",))


class TestPickleDeserializationMitigation:
    """
    Test suite verifying insecure pickle deserialization is prevented.
    """

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(self.temp_dir)
        if os.path.exists("pwned.txt"):
            os.remove("pwned.txt")

    def teardown_method(self):
        if os.path.exists("pwned.txt"):
            os.remove("pwned.txt")

    def test_pickle_deserialization_is_rejected(self):
        """
        Malicious pickle payload must be rejected and must not execute code.
        """
        malicious_config = MaliciousPayload()
        serialized_payload = pickle.dumps(malicious_config)

        with pytest.raises(UnsupportedSerializationFormat):
            self.config_manager.load_config_from_data(serialized_payload)

        assert not os.path.exists("pwned.txt"), "No code execution should occur"

    def test_config_file_upload_rejects_pickle(self):
        """Uploaded pickle-based config files should be rejected safely."""
        malicious_config = ReverseShellPayload()
        malicious_file = os.path.join(self.temp_dir, "malicious.config")
        with open(malicious_file, "wb") as f:
            pickle.dump(malicious_config, f)

        with pytest.raises(UnsupportedSerializationFormat):
            self.config_manager.import_config_file(malicious_file)

        assert not os.path.exists("pwned.txt"), "No code execution should occur"

    def test_api_endpoint_rejects_malicious_pickle_payload(self):
        """
        Simulate API request with malicious pickle payload (base64 encoded) and
        ensure the Flask endpoint rejects it.
        """
        app = app_module.app
        client = app.test_client()

        payload = FileReadPayload()
        serialized = pickle.dumps(payload)
        import base64

        b64_payload = base64.b64encode(serialized).decode()

        resp = client.post(
            "/config/import",
            json={"config_data": b64_payload},
        )
        assert resp.status_code == 400
        assert "Pickle" in resp.get_json().get("error", "")
        assert not os.path.exists("pwned.txt"), "No code execution should occur"

    def test_legitimate_config_still_works(self):
        """Legitimate configs should validate, save, and load successfully."""
        legitimate_config = {
            "theme": "monokai",
            "line_numbers": True,
            "font_size": 16,
            "tab_width": 4,
        }

        self.config_manager.save_config("test_user", legitimate_config)
        loaded = self.config_manager.load_config("test_user")

        assert loaded["theme"] == "monokai"
        assert loaded["line_numbers"] is True
        assert loaded["font_size"] == 16

    def test_no_input_validation_on_deserialization(self):
        """
        Random bytes that look like pickle must raise an exception rather than executing.
        """
        random_malicious_bytes = b"\x80\x04\x95" + pickle.dumps(MaliciousPayload())[3:]

        with pytest.raises(ConfigSerializationError):
            self.config_manager.load_config_from_data(random_malicious_bytes)


class TestVulnerabilityImpactMitigations:
    """Additional tests demonstrating mitigations are effective."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(self.temp_dir)
        if os.path.exists("pwned.txt"):
            os.remove("pwned.txt")

    def teardown_method(self):
        if os.path.exists("pwned.txt"):
            os.remove("pwned.txt")

    def test_attacker_cannot_read_environment_variables_via_pickle(self):
        class EnvLeakPayload:
            def __reduce__(self):
                import os

                return (os.system, ("echo 'ENV_LEAKED' > pwned.txt",))

        malicious_data = pickle.dumps(EnvLeakPayload())

        with pytest.raises(UnsupportedSerializationFormat):
            self.config_manager.load_config_from_data(malicious_data)

        assert not os.path.exists("pwned.txt")

    def test_invalid_json_is_rejected(self):
        bad_json_bytes = b"{this is not valid json}"  # malformed
        with pytest.raises(ConfigSerializationError):
            self.config_manager.load_config_from_data(bad_json_bytes)

    def test_invalid_schema_is_rejected(self):
        invalid_config = {"theme": "nonexistent-theme", "line_numbers": "yes"}
        with pytest.raises(ConfigValidationError):
            self.config_manager.validate_config(invalid_config)

    def test_large_payload_is_rejected(self):
        oversized = b"{" + b"a" * (ConfigManager.MAX_CONFIG_BYTES + 1) + b"}"
        with pytest.raises(ConfigSerializationError):
            self.config_manager.load_config_from_data(oversized)
