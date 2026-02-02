"""
Secure Configuration Manager Module

Replaces unsafe pickle deserialization with JSON-based storage and strict validation.
This module is designed to resist CWE-502 (Deserialization of Untrusted Data).
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from collections import deque
from pathlib import Path
from typing import Any, Deque, Dict, Optional

from pygments.styles import get_all_styles

logger = logging.getLogger(__name__)


class ConfigValidationError(ValueError):
    """Raised when configuration validation fails."""


class ConfigFormatError(ValueError):
    """Raised when configuration data is malformed or not JSON."""


class UserIdValidationError(ValueError):
    """Raised when a user_id contains invalid characters."""


class RateLimiter:
    """Simple in-process rate limiter (token bucket style)."""

    def __init__(self, max_calls: int = 60, period_seconds: int = 60):
        self.max_calls = max_calls
        self.period = period_seconds
        self._calls: Deque[float] = deque()

    def check(self) -> None:
        now = time.time()
        # Drop calls outside the window
        while self._calls and self._calls[0] <= now - self.period:
            self._calls.popleft()
        if len(self._calls) >= self.max_calls:
            raise ConfigValidationError("Rate limit exceeded. Please retry later.")
        self._calls.append(now)


def _load_allowed_themes() -> set:
    try:
        return set(get_all_styles())
    except Exception:  # pragma: no cover - defensive
        # Fallback to a safe subset if Pygments styles can't be loaded
        return {"monokai", "friendly", "colorful", "autumn", "vim", "github", "solarized-dark", "solarized-light"}


ALLOWED_THEMES = _load_allowed_themes()
DEFAULT_THEME = "monokai" if "monokai" in ALLOWED_THEMES else next(iter(ALLOWED_THEMES))

DEFAULT_CONFIG: Dict[str, Any] = {
    "theme": DEFAULT_THEME,
    "line_numbers": True,
    "font_size": 14,
    "tab_width": 4,
    "show_whitespace": False,
    "schema_version": 1,
}

# User IDs restricted to simple safe characters to avoid path traversal
USER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")

# JSON file extension for configs
CONFIG_FILE_EXTENSION = ".json"
# Legacy extension used by vulnerable version
LEGACY_CONFIG_EXTENSION = ".config"

# Keys allowed in config and their validators
_ALLOWED_KEYS = set(DEFAULT_CONFIG.keys())


def validate_user_id(user_id: str) -> str:
    if not user_id or not isinstance(user_id, str):
        raise UserIdValidationError("user_id must be a non-empty string")
    if not USER_ID_PATTERN.match(user_id):
        raise UserIdValidationError(
            "user_id contains invalid characters; allowed: letters, numbers, underscore, dot, dash"
        )
    return user_id


def _validate_theme(theme: Any) -> str:
    if not isinstance(theme, str):
        raise ConfigValidationError("theme must be a string")
    if theme not in ALLOWED_THEMES:
        raise ConfigValidationError(f"theme '{theme}' is not allowed. Allowed themes: {sorted(ALLOWED_THEMES)}")
    return theme


def _validate_bool(name: str, value: Any) -> bool:
    if isinstance(value, bool):
        return value
    raise ConfigValidationError(f"{name} must be a boolean")


def _validate_int(name: str, value: Any, min_value: int, max_value: int) -> int:
    if isinstance(value, bool):  # bool is subclass of int
        raise ConfigValidationError(f"{name} must be an integer, not boolean")
    if not isinstance(value, int):
        raise ConfigValidationError(f"{name} must be an integer")
    if not (min_value <= value <= max_value):
        raise ConfigValidationError(f"{name} must be between {min_value} and {max_value}")
    return value


def validate_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and sanitize a configuration dict.

    Returns a new dict merged with defaults if valid; raises ConfigValidationError otherwise.
    """
    if not isinstance(config, dict):
        raise ConfigValidationError("Config must be a JSON object (dict)")

    unknown_keys = set(config.keys()) - _ALLOWED_KEYS
    if unknown_keys:
        raise ConfigValidationError(f"Unknown config keys: {sorted(unknown_keys)}")

    sanitized = DEFAULT_CONFIG.copy()

    if "theme" in config:
        sanitized["theme"] = _validate_theme(config["theme"])

    if "line_numbers" in config:
        sanitized["line_numbers"] = _validate_bool("line_numbers", config["line_numbers"])

    if "show_whitespace" in config:
        sanitized["show_whitespace"] = _validate_bool("show_whitespace", config["show_whitespace"])

    if "font_size" in config:
        sanitized["font_size"] = _validate_int("font_size", config["font_size"], 8, 72)

    if "tab_width" in config:
        sanitized["tab_width"] = _validate_int("tab_width", config["tab_width"], 2, 8)

    if "schema_version" in config:
        sanitized["schema_version"] = _validate_int("schema_version", config["schema_version"], 1, 1)

    return sanitized


class ConfigManager:
    """
    Manages user configuration for code highlighting using safe JSON serialization.
    All user-provided data is validated before use.
    """

    def __init__(self, config_dir: str = "configs", *, rate_limiter: Optional[RateLimiter] = None):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.rate_limiter = rate_limiter or RateLimiter()

    def _config_path(self, user_id: str, *, legacy: bool = False) -> Path:
        suffix = LEGACY_CONFIG_EXTENSION if legacy else CONFIG_FILE_EXTENSION
        return self.config_dir / f"{user_id}{suffix}"

    def save_config(self, user_id: str, config: Dict[str, Any]) -> Path:
        """
        Validate and save user configuration to a JSON file.

        Args:
            user_id: Unique user identifier
            config: Configuration dictionary
        Returns:
            Path to saved config file
        """
        validate_user_id(user_id)
        sanitized = validate_config(config)
        config_path = self._config_path(user_id)
        with config_path.open("w", encoding="utf-8") as f:
            json.dump(sanitized, f, ensure_ascii=False, indent=2)
        return config_path

    def load_config(self, user_id: str) -> Dict[str, Any]:
        """
        Load user configuration from file (JSON only). If missing, returns defaults.

        Args:
            user_id: Unique user identifier
        Returns:
            Configuration dictionary
        """
        validate_user_id(user_id)
        config_path = self._config_path(user_id)
        if not config_path.exists():
            # Attempt legacy filename (still expecting JSON content)
            legacy_path = self._config_path(user_id, legacy=True)
            if not legacy_path.exists():
                return DEFAULT_CONFIG.copy()
            config_path = legacy_path

        with config_path.open("r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError as exc:  # Malformed or legacy pickle content
                logger.warning("Config file for user '%s' is not valid JSON: %s", user_id, exc)
                raise ConfigFormatError(
                    "Configuration file is not valid JSON. Legacy pickle files are not supported for security reasons."
                ) from exc
        return validate_config(data)

    def load_config_from_data(self, config_data: bytes) -> Dict[str, Any]:
        """
        Load configuration from raw bytes (e.g., from API upload).

        Only JSON is accepted. Any non-JSON input is rejected and no code execution occurs.
        """
        self.rate_limiter.check()
        if not isinstance(config_data, (bytes, bytearray)):
            raise ConfigFormatError("config_data must be bytes")
        try:
            text = config_data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ConfigFormatError("Configuration data must be UTF-8 encoded JSON") from exc
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ConfigFormatError("Configuration data is not valid JSON") from exc
        return validate_config(data)

    def import_config_file(self, file_path: str | os.PathLike[str]) -> Dict[str, Any]:
        """
        Import configuration from uploaded file (expects JSON content). Non-JSON files are rejected.
        """
        self.rate_limiter.check()
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(file_path)
        data_bytes = path.read_bytes()
        return self.load_config_from_data(data_bytes)


def is_pickle_payload(data: bytes) -> bool:
    """Lightweight heuristic to detect pickle payload signature. Used for logging/metrics."""
    # Most pickle streams start with 0x80 0x04 (protocol 4) or similar
    return len(data) >= 2 and data[0] == 0x80 and data[1] in {0x02, 0x03, 0x04, 0x05}
