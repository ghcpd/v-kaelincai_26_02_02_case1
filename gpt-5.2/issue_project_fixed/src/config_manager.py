"""Configuration Manager (SECURE)

Fixes CWE-502 (Deserialization of Untrusted Data) by removing all pickle usage
and replacing it with JSON serialization plus strict validation.

Supported config is a JSON object with a small, validated schema:
- theme: str
- line_numbers: bool
- font_size: int (8..72)
- tab_width: int (1..16)
- show_whitespace: bool

Any unknown keys, wrong types, or invalid values are rejected.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional


class ConfigValidationError(ValueError):
    """Raised when a user configuration fails validation."""


@dataclass(frozen=True)
class ConfigSchema:
    allowed_themes: tuple[str, ...] = (
        'monokai',
        'github',
        'vim',
        'solarized-dark',
        'solarized-light',
    )

    min_font_size: int = 8
    max_font_size: int = 72
    min_tab_width: int = 1
    max_tab_width: int = 16


class ConfigManager:
    """Manages user configuration for code highlighting safely."""

    DEFAULT_CONFIG: Dict[str, Any] = {
        'theme': 'monokai',
        'line_numbers': True,
        'font_size': 14,
        'tab_width': 4,
        'show_whitespace': False,
    }

    _USER_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$')

    def __init__(self, config_dir: str = 'configs', schema: Optional[ConfigSchema] = None):
        self.config_dir = config_dir
        self.schema = schema or ConfigSchema()
        os.makedirs(config_dir, exist_ok=True)

    def save_config(self, user_id: str, config: Mapping[str, Any]) -> str:
        """Save user configuration to a file (as UTF-8 JSON)."""
        safe_user_id = self._sanitize_user_id(user_id)
        normalized = self.normalize_and_validate_config(config)

        config_path = os.path.join(self.config_dir, f"{safe_user_id}.config")
        tmp_path = f"{config_path}.tmp"

        with open(tmp_path, 'wb') as f:
            f.write(self.dump_config_to_bytes(normalized))
        os.replace(tmp_path, config_path)

        return config_path

    def load_config(self, user_id: str) -> Dict[str, Any]:
        """Load user configuration from file.

        If no config exists, returns default config.
        If a stored config is invalid/corrupt, returns default config.
        """
        safe_user_id = self._sanitize_user_id(user_id)
        config_path = os.path.join(self.config_dir, f"{safe_user_id}.config")

        if not os.path.exists(config_path):
            return self.DEFAULT_CONFIG.copy()

        try:
            with open(config_path, 'rb') as f:
                raw = f.read()
            loaded = self.load_config_from_data(raw)
            return self.normalize_and_validate_config(loaded)
        except Exception:
            # Fail closed to defaults (no code execution possible, no pickle).
            return self.DEFAULT_CONFIG.copy()

    def load_config_from_data(self, config_data: bytes) -> Dict[str, Any]:
        """Load configuration from raw bytes.

        Only UTF-8 JSON is accepted.
        Pickle (and other non-JSON) payloads are rejected.
        """
        text = self._decode_utf8(config_data)

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as e:
            raise ConfigValidationError(f"Invalid JSON config: {e}") from e

        if not isinstance(parsed, dict):
            raise ConfigValidationError("Config must be a JSON object")

        # Validate and normalize.
        return self.normalize_and_validate_config(parsed)

    def import_config_file(self, file_path: str) -> Dict[str, Any]:
        """Import configuration from an uploaded file safely (JSON-only)."""
        with open(file_path, 'rb') as f:
            raw = f.read()
        return self.load_config_from_data(raw)

    def dump_config_to_bytes(self, config: Mapping[str, Any]) -> bytes:
        """Serialize config to bytes (UTF-8 JSON)."""
        normalized = self.normalize_and_validate_config(config)
        return json.dumps(normalized, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

    def normalize_and_validate_config(self, config: Mapping[str, Any]) -> Dict[str, Any]:
        """Return a normalized validated config merged with defaults."""
        if not isinstance(config, Mapping):
            raise ConfigValidationError("Config must be a mapping/object")

        allowed_keys = set(self.DEFAULT_CONFIG.keys())
        incoming_keys = set(config.keys())
        unknown = incoming_keys - allowed_keys
        if unknown:
            raise ConfigValidationError(f"Unknown config keys: {sorted(unknown)}")

        merged: Dict[str, Any] = self.DEFAULT_CONFIG.copy()
        merged.update(dict(config))

        # theme
        theme = merged.get('theme')
        if not isinstance(theme, str) or not theme:
            raise ConfigValidationError("'theme' must be a non-empty string")
        if theme not in self.schema.allowed_themes:
            raise ConfigValidationError(
                f"'theme' must be one of {list(self.schema.allowed_themes)}"
            )

        # line_numbers
        line_numbers = merged.get('line_numbers')
        if not isinstance(line_numbers, bool):
            raise ConfigValidationError("'line_numbers' must be a boolean")

        # font_size
        font_size = merged.get('font_size')
        if not isinstance(font_size, int):
            raise ConfigValidationError("'font_size' must be an integer")
        if not (self.schema.min_font_size <= font_size <= self.schema.max_font_size):
            raise ConfigValidationError(
                f"'font_size' must be between {self.schema.min_font_size} and {self.schema.max_font_size}"
            )

        # tab_width
        tab_width = merged.get('tab_width')
        if not isinstance(tab_width, int):
            raise ConfigValidationError("'tab_width' must be an integer")
        if not (self.schema.min_tab_width <= tab_width <= self.schema.max_tab_width):
            raise ConfigValidationError(
                f"'tab_width' must be between {self.schema.min_tab_width} and {self.schema.max_tab_width}"
            )

        # show_whitespace
        show_whitespace = merged.get('show_whitespace')
        if not isinstance(show_whitespace, bool):
            raise ConfigValidationError("'show_whitespace' must be a boolean")

        return merged

    def _sanitize_user_id(self, user_id: str) -> str:
        if not isinstance(user_id, str) or not user_id:
            raise ConfigValidationError("user_id is required")
        if not self._USER_ID_RE.fullmatch(user_id):
            raise ConfigValidationError(
                "Invalid user_id. Use 1-64 chars: letters, numbers, '_' or '-'"
            )
        return user_id

    def _decode_utf8(self, data: bytes) -> str:
        if not isinstance(data, (bytes, bytearray)):
            raise ConfigValidationError("config_data must be bytes")

        # Quick reject of classic pickle protocol header 0x80 to produce clearer errors.
        # (No security reliance on this check; JSON parsing would fail anyway.)
        if len(data) >= 1 and data[0] == 0x80:
            raise ConfigValidationError("Pickle data is not accepted")

        try:
            return data.decode('utf-8')
        except UnicodeDecodeError as e:
            raise ConfigValidationError("Config data must be UTF-8 JSON") from e
