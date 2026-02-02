"""
Configuration Manager Module (Secure)

Replaces unsafe pickle deserialization with JSON-based serialization and
strict input validation to prevent arbitrary code execution (CWE-502).
"""
import json
import os
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class ConfigValidationError(ValueError):
    """Raised when configuration data is invalid or untrusted."""


class ConfigManager:
    """
    Manages user configuration for code highlighting securely.

    - Uses JSON for serialization (no code execution)
    - Validates configuration schema and values
    - Applies defaults for missing values
    """

    DEFAULT_CONFIG: Dict[str, Any] = {
        'theme': 'monokai',
        'line_numbers': True,
        'font_size': 14,
        'tab_width': 4,
        'show_whitespace': False,
    }

    ALLOWED_KEYS = set(DEFAULT_CONFIG.keys())
    ALLOWED_THEMES = {
        'monokai', 'github', 'vim', 'solarized-dark', 'solarized-light', 'friendly', 'colorful'
    }

    def __init__(self, config_dir: str = 'configs'):
        self.config_dir = config_dir
        os.makedirs(config_dir, exist_ok=True)

    # -----------------------------------------------------
    # Public API
    # -----------------------------------------------------
    def save_config(self, user_id: str, config: Dict[str, Any]) -> str:
        """
        Validate and persist a user configuration to disk as JSON.
        Raises ConfigValidationError on invalid config.
        Returns the path to the saved config file.
        """
        sanitized = self.validate_config(config)
        config_path = self._config_path(user_id)
        self._write_json_file(config_path, sanitized)
        return config_path

    def load_config(self, user_id: str) -> Dict[str, Any]:
        """
        Load a user configuration from disk.
        Returns defaults when file is missing.
        Returns defaults on parse/validation failure (and logs the error).
        """
        config_path = self._config_path(user_id)
        if not os.path.exists(config_path):
            return self.DEFAULT_CONFIG.copy()

        try:
            data = self._read_json_file(config_path)
            return self.validate_config(data)
        except Exception as exc:
            logger.warning("Invalid config for user %s; using defaults: %s", user_id, exc)
            return self.DEFAULT_CONFIG.copy()

    def load_config_from_data(self, config_data: bytes) -> Dict[str, Any]:
        """
        Load configuration from raw bytes (e.g., from API upload).

        - Accepts bytes or UTF-8 str JSON.
        - Rejects pickle and any non-JSON payloads.
        - Raises ConfigValidationError on invalid input.
        """
        if isinstance(config_data, str):
            raw = config_data
        else:
            try:
                raw = config_data.decode('utf-8')
            except Exception as exc:
                raise ConfigValidationError(f"Config data must be UTF-8 JSON: {exc}") from exc

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ConfigValidationError(f"Invalid JSON config: {exc}") from exc

        return self.validate_config(parsed)

    def import_config_file(self, file_path: str) -> Dict[str, Any]:
        """
        Import configuration from a file uploaded by user.
        The file must contain UTF-8 JSON.
        """
        with open(file_path, 'rb') as f:
            content = f.read()
        return self.load_config_from_data(content)

    # -----------------------------------------------------
    # Validation
    # -----------------------------------------------------
    def validate_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate configuration schema and values.
        Returns a sanitized config merged with defaults.
        Raises ConfigValidationError on any violation.
        """
        if not isinstance(config, dict):
            raise ConfigValidationError("Config must be a JSON object (dict)")

        sanitized = self.DEFAULT_CONFIG.copy()
        for key, value in config.items():
            if key not in self.ALLOWED_KEYS:
                raise ConfigValidationError(f"Unknown config key: {key}")

            if key == 'theme':
                if not isinstance(value, str):
                    raise ConfigValidationError("theme must be a string")
                if value not in self.ALLOWED_THEMES:
                    raise ConfigValidationError(f"theme must be one of {sorted(self.ALLOWED_THEMES)}")
            elif key == 'line_numbers':
                if not isinstance(value, bool):
                    raise ConfigValidationError("line_numbers must be a boolean")
            elif key == 'show_whitespace':
                if not isinstance(value, bool):
                    raise ConfigValidationError("show_whitespace must be a boolean")
            elif key == 'font_size':
                if not isinstance(value, int):
                    raise ConfigValidationError("font_size must be an integer")
                if not (6 <= value <= 72):
                    raise ConfigValidationError("font_size must be between 6 and 72")
            elif key == 'tab_width':
                if not isinstance(value, int):
                    raise ConfigValidationError("tab_width must be an integer")
                if not (2 <= value <= 8):
                    raise ConfigValidationError("tab_width must be between 2 and 8")
            sanitized[key] = value

        return sanitized

    # -----------------------------------------------------
    # Helpers
    # -----------------------------------------------------
    def _config_path(self, user_id: str) -> str:
        safe_user_id = str(user_id).replace(os.sep, '_')
        return os.path.join(self.config_dir, f"{safe_user_id}.json")

    def _write_json_file(self, path: str, data: Dict[str, Any]) -> None:
        tmp_path = f"{path}.tmp"
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, sort_keys=True)
        os.replace(tmp_path, path)

    def _read_json_file(self, path: str) -> Dict[str, Any]:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
