"""Security tests to ensure unsafe deserialization is not possible."""

from __future__ import annotations

import os
import pickle
from pathlib import Path

import pytest

from src.app import create_app
from src.config_manager import ConfigManager, ConfigValidationError


class MaliciousPayload:
    def __reduce__(self):
        return (os.system, ("echo PWNED > pwned.txt",))


def test_pickle_payload_rejected_no_execution(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    payload = pickle.dumps(MaliciousPayload())

    manager = ConfigManager()
    with pytest.raises(ConfigValidationError):
        manager.load_config_from_data(payload)

    assert not (tmp_path / "pwned.txt").exists()


def test_endpoint_rejects_non_json_bytes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    payload = pickle.dumps(MaliciousPayload())

    app = create_app()
    client = app.test_client()

    response = client.post("/api/config/load", data=payload)
    assert response.status_code == 400
    assert not (tmp_path / "pwned.txt").exists()


def test_invalid_config_rejected() -> None:
    manager = ConfigManager()
    with pytest.raises(ConfigValidationError):
        manager.validate_config(
            {
                "theme": "default",
                "language": "python",
                "line_numbers": True,
                "style": "default",
                "unexpected": "nope",
            }
        )
