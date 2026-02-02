"""Secure configuration manager.

Replaces unsafe pickle deserialization with validated JSON handling.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict

from jsonschema import Draft7Validator


CONFIG_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "theme": {"type": "string", "minLength": 1, "maxLength": 50},
        "language": {"type": "string", "minLength": 1, "maxLength": 50},
        "line_numbers": {"type": "boolean"},
        "style": {"type": "string", "minLength": 1, "maxLength": 50},
    },
    "required": ["theme", "language", "line_numbers", "style"],
}


class ConfigValidationError(ValueError):
    """Raised when configuration data is invalid."""


@dataclass(frozen=True)
class ConfigManager:
    """Manages secure serialization and validation of user configuration."""

    default_config: Dict[str, Any] = None

    def __post_init__(self) -> None:
        if self.default_config is None:
            object.__setattr__(
                self,
                "default_config",
                {
                    "theme": "default",
                    "language": "python",
                    "line_numbers": True,
                    "style": "default",
                },
            )

    @staticmethod
    def _validate_schema(config: Dict[str, Any]) -> None:
        validator = Draft7Validator(CONFIG_SCHEMA)
        errors = sorted(validator.iter_errors(config), key=lambda e: e.path)
        if errors:
            messages = "; ".join(error.message for error in errors)
            raise ConfigValidationError(messages)

    def validate_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and normalize configuration data."""
        if not isinstance(config, dict):
            raise ConfigValidationError("Config must be a JSON object.")

        merged = {**self.default_config, **config}
        self._validate_schema(merged)
        return merged

    def load_config_from_data(self, config_data: bytes) -> Dict[str, Any]:
        """Load configuration from raw bytes using JSON deserialization."""
        if not isinstance(config_data, (bytes, bytearray)):
            raise ConfigValidationError("Config data must be bytes.")

        try:
            text = config_data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ConfigValidationError("Config data must be UTF-8 JSON.") from exc

        try:
            config = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ConfigValidationError("Config data is not valid JSON.") from exc

        return self.validate_config(config)

    def save_config_to_data(self, config: Dict[str, Any]) -> bytes:
        """Serialize configuration to JSON bytes after validation."""
        normalized = self.validate_config(config)
        return json.dumps(normalized, separators=(",", ":"), sort_keys=True).encode("utf-8")

    def load_config_from_file(self, file_path: str) -> Dict[str, Any]:
        """Load configuration from a JSON file path."""
        with open(file_path, "rb") as handle:
            return self.load_config_from_data(handle.read())

    def save_config_to_file(self, file_path: str, config: Dict[str, Any]) -> None:
        """Save configuration to a JSON file path."""
        data = self.save_config_to_data(config)
        with open(file_path, "wb") as handle:
            handle.write(data)
