"""
Secure Configuration Manager Module

Replaces insecure pickle deserialization with safe JSON-based serialization
plus strict schema validation to prevent arbitrary code execution.
"""

from __future__ import annotations

import json
import os
from typing import Dict, Any, Set
from json import JSONDecodeError
from pygments.styles import get_all_styles

__all__ = [
    "ConfigManager",
    "ConfigValidationError",
    "ConfigSerializationError",
    "UnsupportedSerializationFormat",
]


class ConfigValidationError(ValueError):
    """Raised when configuration fails schema or type validation."""


class ConfigSerializationError(ValueError):
    """Raised when configuration bytes cannot be safely deserialized."""


class UnsupportedSerializationFormat(ConfigSerializationError):
    """Raised when an unsupported serialization format (e.g., pickle) is detected."""


class ConfigManager:
    """
    Manages user configuration for code highlighting securely.

    Key security measures:
    - Uses JSON for serialization (no code execution)
    - Validates structure, allowed keys, types, and ranges
    - Rejects inputs that look like pickle payloads
    - Bounded input size to mitigate DoS via oversized payloads
    """

    DEFAULT_CONFIG: Dict[str, Any] = {
        "theme": "monokai",
        "line_numbers": True,
        "font_size": 14,
        "tab_width": 4,
        "show_whitespace": False,
    }

    ALLOWED_KEYS: Set[str] = {
        "theme",
        "line_numbers",
        "font_size",
        "tab_width",
        "show_whitespace",
    }

    MAX_CONFIG_BYTES: int = 64 * 1024  # 64 KB safeguard

    def __init__(self, config_dir: str = "configs"):
        self.config_dir = config_dir
        os.makedirs(config_dir, exist_ok=True)
        # Cache available themes once to avoid repeated lookups
        self._available_themes = set(get_all_styles())
        # Ensure default theme is recognized even if pygments theme list differs
        self._available_themes.update({self.DEFAULT_CONFIG["theme"]})

    # ---------------------------- Public API ----------------------------
    def validate_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Public wrapper to validate and normalize config objects."""
        return self._validate_and_normalize(config)

    def save_config(self, user_id: str, config: Dict[str, Any]) -> str:
        """
        Validate and persist user configuration as JSON.

        Args:
            user_id: Unique user identifier
            config: Configuration dictionary

        Returns:
            Path to saved config file
        """
        validated = self._validate_and_normalize(config)
        config_path = self._get_config_path(user_id)
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(validated, f, indent=2, sort_keys=True)
        return config_path

    def load_config(self, user_id: str) -> Dict[str, Any]:
        """
        Load user configuration from JSON file, falling back to defaults.

        Args:
            user_id: Unique user identifier

        Returns:
            Configuration dictionary
        """
        config_path = self._get_config_path(user_id)
        if not os.path.exists(config_path):
            return self.DEFAULT_CONFIG.copy()

        with open(config_path, "rb") as f:
            raw = f.read(self.MAX_CONFIG_BYTES + 1)

        if len(raw) > self.MAX_CONFIG_BYTES:
            raise ConfigSerializationError(
                f"Config file too large (>{self.MAX_CONFIG_BYTES} bytes)"
            )

        config = self._deserialize_json_bytes(raw)
        return self._validate_and_normalize(config)

    def load_config_from_data(self, config_data: bytes) -> Dict[str, Any]:
        """
        Load configuration from raw bytes (e.g., API upload), safely.

        Args:
            config_data: Serialized configuration bytes (JSON expected)

        Returns:
            Configuration dictionary
        """
        if len(config_data) > self.MAX_CONFIG_BYTES:
            raise ConfigSerializationError(
                f"Config payload too large (>{self.MAX_CONFIG_BYTES} bytes)"
            )
        config = self._deserialize_json_bytes(config_data)
        return self._validate_and_normalize(config)

    def import_config_file(self, file_path: str) -> Dict[str, Any]:
        """
        Import configuration from an uploaded file (JSON only).

        Args:
            file_path: Path to uploaded config file

        Returns:
            Configuration dictionary
        """
        with open(file_path, "rb") as f:
            raw = f.read(self.MAX_CONFIG_BYTES + 1)
        if len(raw) > self.MAX_CONFIG_BYTES:
            raise ConfigSerializationError(
                f"Config file too large (>{self.MAX_CONFIG_BYTES} bytes)"
            )
        config = self._deserialize_json_bytes(raw)
        return self._validate_and_normalize(config)

    # ------------------------- Internal helpers -------------------------
    def _get_config_path(self, user_id: str) -> str:
        # Maintain .config extension for backward compatibility, but content is JSON
        safe_user_id = str(user_id).replace(os.sep, "_")
        return os.path.join(self.config_dir, f"{safe_user_id}.config")

    def _deserialize_json_bytes(self, raw: bytes) -> Dict[str, Any]:
        """Decode UTF-8 JSON bytes after rejecting obvious pickle payloads."""
        if self._looks_like_pickle(raw):
            raise UnsupportedSerializationFormat(
                "Pickle data detected; only JSON is supported for security."
            )
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ConfigSerializationError(f"Invalid UTF-8 in config data: {exc}") from exc

        try:
            parsed = json.loads(text)
        except JSONDecodeError as exc:
            raise ConfigSerializationError(f"Invalid JSON config data: {exc}") from exc

        if not isinstance(parsed, dict):
            raise ConfigValidationError("Config must be a JSON object/dictionary")

        return parsed

    def _validate_and_normalize(self, config: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(config, dict):
            raise ConfigValidationError("Config must be a dictionary")

        unknown_keys = set(config.keys()) - self.ALLOWED_KEYS
        if unknown_keys:
            raise ConfigValidationError(f"Unsupported config keys: {sorted(unknown_keys)}")

        normalized = self.DEFAULT_CONFIG.copy()
        normalized.update(config)

        # Validate theme
        theme = normalized.get("theme")
        if not isinstance(theme, str):
            raise ConfigValidationError("'theme' must be a string")
        if theme not in self._available_themes:
            raise ConfigValidationError(
                f"Invalid theme '{theme}'. Allowed: {sorted(self._available_themes)}"
            )

        # Validate line_numbers
        if not isinstance(normalized.get("line_numbers"), bool):
            raise ConfigValidationError("'line_numbers' must be a boolean")

        # Validate show_whitespace
        if not isinstance(normalized.get("show_whitespace"), bool):
            raise ConfigValidationError("'show_whitespace' must be a boolean")

        # Validate font_size
        font_size = normalized.get("font_size")
        if not isinstance(font_size, int):
            raise ConfigValidationError("'font_size' must be an integer")
        if not (8 <= font_size <= 72):
            raise ConfigValidationError("'font_size' must be between 8 and 72")

        # Validate tab_width
        tab_width = normalized.get("tab_width")
        if not isinstance(tab_width, int):
            raise ConfigValidationError("'tab_width' must be an integer")
        if not (2 <= tab_width <= 8):
            raise ConfigValidationError("'tab_width' must be between 2 and 8")

        return normalized

    @staticmethod
    def _looks_like_pickle(raw: bytes) -> bool:
        """
        Heuristic to detect Python pickle streams to proactively reject them.

        Pickle protocol opcodes typically begin with 0x80 (PROTOCOL) followed by
        a protocol version byte (currently 0-5). This is not foolproof but
        effectively blocks the standard pickle payloads used in attacks.
        """
        return len(raw) >= 2 and raw[0] == 0x80 and raw[1] in {0, 1, 2, 3, 4, 5}
