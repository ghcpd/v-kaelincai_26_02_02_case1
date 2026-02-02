"""
Configuration Manager Module - SECURE VERSION

This module provides SAFE configuration management using JSON serialization.
All pickle usage has been removed to prevent arbitrary code execution.
"""

import json
import os
from typing import Dict, Any
from jsonschema import validate, ValidationError, Draft7Validator


class ConfigManager:
    """
    Manages user configuration for code highlighting using secure JSON serialization.
    
    SECURITY IMPROVEMENTS:
    - Replaced pickle with JSON (safe serialization format)
    - Added schema validation for all configs
    - Input sanitization and type checking
    - No arbitrary code execution possible
    """
    
    DEFAULT_CONFIG = {
        'theme': 'monokai',
        'line_numbers': True,
        'font_size': 14,
        'tab_width': 4,
        'show_whitespace': False
    }
    
    # JSON Schema for configuration validation
    CONFIG_SCHEMA = {
        "type": "object",
        "properties": {
            "theme": {
                "type": "string",
                "enum": [
                    "monokai", "github-dark", "vim", "emacs", "solarized-dark",
                    "solarized-light", "default", "colorful", "friendly",
                    "fruity", "manni", "native", "pastie", "tango",
                    "dracula", "one-dark", "nord", "gruvbox-dark"
                ]
            },
            "line_numbers": {"type": "boolean"},
            "font_size": {
                "type": "integer",
                "minimum": 8,
                "maximum": 72
            },
            "tab_width": {
                "type": "integer",
                "minimum": 1,
                "maximum": 8
            },
            "show_whitespace": {"type": "boolean"}
        },
        "additionalProperties": False
    }
    
    def __init__(self, config_dir: str = 'configs'):
        self.config_dir = config_dir
        os.makedirs(config_dir, exist_ok=True)
    
    def _validate_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate configuration against schema.
        
        Args:
            config: Configuration dictionary to validate
            
        Returns:
            Validated configuration (merged with defaults for missing keys)
            
        Raises:
            ValidationError: If config doesn't match schema
            ValueError: If config is not a dictionary
        """
        if not isinstance(config, dict):
            raise ValueError("Configuration must be a dictionary")
        
        # Validate against schema (strict mode)
        try:
            validate(instance=config, schema=self.CONFIG_SCHEMA)
        except ValidationError as e:
            raise ValueError(f"Invalid configuration: {e.message}")
        
        # Merge with defaults for any missing keys
        validated_config = self.DEFAULT_CONFIG.copy()
        validated_config.update(config)
        
        return validated_config
    
    def save_config(self, user_id: str, config: Dict[str, Any]) -> str:
        """
        Save user configuration to a JSON file.
        
        SECURITY: Uses JSON instead of pickle - no code execution possible.
        
        Args:
            user_id: Unique user identifier (sanitized)
            config: Configuration dictionary
            
        Returns:
            Path to saved config file
            
        Raises:
            ValueError: If user_id or config is invalid
        """
        # Sanitize user_id to prevent path traversal
        safe_user_id = self._sanitize_user_id(user_id)
        
        # Validate configuration
        validated_config = self._validate_config(config)
        
        config_path = os.path.join(self.config_dir, f"{safe_user_id}.json")
        
        # Save as JSON (human-readable and safe)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(validated_config, f, indent=2)
        
        return config_path
    
    def load_config(self, user_id: str) -> Dict[str, Any]:
        """
        Load user configuration from JSON file.
        
        SECURITY: Uses json.load() which only deserializes data, no code execution.
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            Configuration dictionary (validated)
        """
        safe_user_id = self._sanitize_user_id(user_id)
        config_path = os.path.join(self.config_dir, f"{safe_user_id}.json")
        
        if not os.path.exists(config_path):
            return self.DEFAULT_CONFIG.copy()
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Validate loaded config
            return self._validate_config(config)
        
        except (json.JSONDecodeError, ValueError) as e:
            # If config file is corrupted, return default
            print(f"Warning: Failed to load config for {user_id}: {e}")
            return self.DEFAULT_CONFIG.copy()
    
    def load_config_from_data(self, config_data: bytes) -> Dict[str, Any]:
        """
        Load configuration from raw bytes (e.g., from API upload).
        
        SECURITY FIX: This was the PRIMARY vulnerability.
        Now uses JSON instead of pickle - completely safe.
        
        Args:
            config_data: JSON-serialized configuration bytes
            
        Returns:
            Configuration dictionary (validated)
            
        Raises:
            ValueError: If data is not valid JSON or doesn't match schema
        """
        if not isinstance(config_data, bytes):
            raise ValueError("Configuration data must be bytes")
        
        if len(config_data) > 1024 * 10:  # 10KB limit
            raise ValueError("Configuration data too large (max 10KB)")
        
        try:
            # Decode bytes to string
            config_str = config_data.decode('utf-8')
            
            # Parse JSON (safe - no code execution)
            config = json.loads(config_str)
            
            # Validate configuration
            return self._validate_config(config)
        
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            raise ValueError(f"Invalid JSON data: {e}")
    
    def import_config_file(self, file_path: str) -> Dict[str, Any]:
        """
        Import configuration from uploaded JSON file.
        
        SECURITY FIX: Only accepts JSON files, validates content.
        
        Args:
            file_path: Path to uploaded config file
            
        Returns:
            Configuration dictionary (validated)
            
        Raises:
            ValueError: If file is not valid JSON or doesn't match schema
        """
        if not os.path.exists(file_path):
            raise ValueError(f"Config file not found: {file_path}")
        
        # Check file size (prevent DoS)
        file_size = os.path.getsize(file_path)
        if file_size > 1024 * 10:  # 10KB limit
            raise ValueError("Config file too large (max 10KB)")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Validate configuration
            return self._validate_config(config)
        
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise ValueError(f"Invalid JSON file: {e}")
    
    def _sanitize_user_id(self, user_id: str) -> str:
        """
        Sanitize user_id to prevent path traversal attacks.
        
        Args:
            user_id: Raw user identifier
            
        Returns:
            Sanitized user_id (safe for use in file paths)
            
        Raises:
            ValueError: If user_id is invalid
        """
        if not user_id or not isinstance(user_id, str):
            raise ValueError("user_id must be a non-empty string")
        
        # Remove any path traversal attempts
        safe_id = user_id.replace('..', '').replace('/', '').replace('\\', '')
        
        # Allow only alphanumeric, underscore, and hyphen
        safe_id = ''.join(c for c in safe_id if c.isalnum() or c in ('_', '-'))
        
        if not safe_id:
            raise ValueError("user_id contains only invalid characters")
        
        # Limit length
        if len(safe_id) > 64:
            safe_id = safe_id[:64]
        
        return safe_id
    
    def export_config_to_json_string(self, user_id: str) -> str:
        """
        Export user configuration as JSON string.
        
        Args:
            user_id: User identifier
            
        Returns:
            JSON string representation of config
        """
        config = self.load_config(user_id)
        return json.dumps(config, indent=2)
