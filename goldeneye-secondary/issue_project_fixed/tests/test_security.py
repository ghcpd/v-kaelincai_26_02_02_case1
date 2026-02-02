"""
Security Tests - Ensure no unsafe deserialization (CWE-502)

These tests MUST PASS to confirm the vulnerability is fixed.
"""

import base64
import os
import pickle  # Used only to craft malicious payloads (not for app logic)
import sys
import tempfile
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config_manager import (  # noqa: E402
    DEFAULT_CONFIG,
    ConfigFormatError,
    ConfigManager,
    ConfigValidationError,
)
from src.app import app as flask_app  # noqa: E402


class MaliciousPayload:
    """
    Exploit class that executes code during pickle deserialization.
    When unpickled, this object will execute arbitrary commands.
    """

    def __reduce__(self):
        import os

        return (os.system, ("echo PWNED > pwned.txt",))


class ReverseShellPayload:
    def __reduce__(self):
        import os

        return (os.system, ('echo "Reverse shell payload executed" > pwned.txt',))


class FileReadPayload:
    def __reduce__(self):
        import os

        return (os.system, ('echo "Sensitive file accessed" > pwned.txt',))


class TestSecureDeserialization:
    """Ensure that malicious pickle payloads cannot execute."""

    def setup_method(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_manager = ConfigManager(self.temp_dir)
        if os.path.exists("pwned.txt"):
            os.remove("pwned.txt")

    def teardown_method(self):
        if os.path.exists("pwned.txt"):
            os.remove("pwned.txt")

    def test_pickle_deserialization_is_rejected(self):
        """Malicious pickle bytes must be rejected with ConfigFormatError."""
        malicious_config = MaliciousPayload()
        serialized_payload = pickle.dumps(malicious_config)

        with pytest.raises(ConfigFormatError):
            self.config_manager.load_config_from_data(serialized_payload)

        assert not os.path.exists("pwned.txt"), "No code execution should occur"

    def test_config_file_upload_rejects_pickle(self):
        """Importing a .config file containing pickled data must be rejected."""
        malicious_config = ReverseShellPayload()
        malicious_file = self.temp_dir / "malicious.config"
        with malicious_file.open("wb") as f:
            pickle.dump(malicious_config, f)

        with pytest.raises(ConfigFormatError):
            self.config_manager.import_config_file(malicious_file)

        assert not os.path.exists("pwned.txt"), "No code execution should occur"

    def test_api_endpoint_rejects_pickle_payload(self):
        """Flask /config/import must not accept pickle payloads."""
        malicious_config = FileReadPayload()
        serialized_payload = pickle.dumps(malicious_config)
        payload_b64 = base64.b64encode(serialized_payload).decode()

        client = flask_app.test_client()
        resp = client.post("/config/import", json={"config_data": payload_b64})

        assert resp.status_code == 400
        assert "error" in resp.get_json()
        assert not os.path.exists("pwned.txt")

    def test_legitimate_config_still_works(self):
        """Legitimate JSON config should save and load correctly."""
        legitimate_config = {
            "theme": DEFAULT_CONFIG["theme"],
            "line_numbers": True,
            "font_size": 16,
            "tab_width": 4,
            "show_whitespace": False,
        }

        # Save and load legitimate config
        self.config_manager.save_config("test_user", legitimate_config)
        loaded_config = self.config_manager.load_config("test_user")

        assert loaded_config["theme"] == legitimate_config["theme"]
        assert loaded_config["line_numbers"] is True
        assert loaded_config["font_size"] == 16

    def test_attacker_cannot_read_environment_variables(self):
        """Malicious payload intended to read env vars must be rejected."""

        class EnvLeakPayload:
            def __reduce__(self_inner):
                import os

                return (os.system, ('echo "ENV_LEAKED" > pwned.txt',))

        malicious_data = pickle.dumps(EnvLeakPayload())

        with pytest.raises(ConfigFormatError):
            self.config_manager.load_config_from_data(malicious_data)

        assert not os.path.exists("pwned.txt")

    def test_input_validation_on_deserialization(self):
        """Arbitrary bytes should be rejected with a clear exception."""
        random_malicious_bytes = b"\x80\x04\x95" + pickle.dumps(MaliciousPayload())[3:]

        with pytest.raises(ConfigFormatError):
            self.config_manager.load_config_from_data(random_malicious_bytes)

    def test_import_requires_json(self):
        """Non-JSON text should be rejected."""
        with pytest.raises(ConfigFormatError):
            self.config_manager.load_config_from_data(b"not json")

    def test_rate_limiting_protects_from_abuse(self):
        """Excessive calls should be rate limited."""
        # Create a very small rate limiter for test
        from src.config_manager import RateLimiter

        limiter = RateLimiter(max_calls=2, period_seconds=1)
        mgr = ConfigManager(self.temp_dir, rate_limiter=limiter)
        ok_payload = b"{}"
        mgr.load_config_from_data(ok_payload)
        mgr.load_config_from_data(ok_payload)
        with pytest.raises(ConfigValidationError):
            mgr.load_config_from_data(ok_payload)


class TestFlaskIntegration:
    """Integration tests for Flask endpoints."""

    def setup_method(self):
        if os.path.exists("pwned.txt"):
            os.remove("pwned.txt")
        self.client = flask_app.test_client()

    def teardown_method(self):
        if os.path.exists("pwned.txt"):
            os.remove("pwned.txt")

    def test_save_and_load_round_trip(self):
        payload = {
            "user_id": "flask_user",
            "config": {"theme": "monokai", "line_numbers": False, "font_size": 12, "tab_width": 4},
        }
        resp = self.client.post("/config/save", json=payload)
        assert resp.status_code == 201

        resp2 = self.client.get("/config/load", query_string={"user_id": "flask_user"})
        assert resp2.status_code == 200
        data = resp2.get_json()
        assert data["config"]["line_numbers"] is False
        assert data["config"]["font_size"] == 12

    def test_import_rejects_binary_content_type(self):
        resp = self.client.post("/config/import", data=b"\x80\x04\x95")
        # Flask will treat this as form-data or octet-stream; our handler expects JSON and will 400
        assert resp.status_code in {400, 415}

    def test_highlight_endpoint_uses_config(self):
        # Save config first
        self.client.post(
            "/config/save",
            json={"user_id": "hl", "config": {"theme": "monokai", "line_numbers": True}},
        )
        resp = self.client.post(
            "/highlight",
            json={"user_id": "hl", "code": "x = 1\nprint(x)", "language": "python"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert "html" in data and "highlight" in data["html"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
