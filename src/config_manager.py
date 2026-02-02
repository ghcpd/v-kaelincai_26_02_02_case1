"""
Configuration Manager Module

WARNING: This module contains a DELIBERATE security vulnerability for testing purposes.
DO NOT use in production. The pickle deserialization is unsafe and allows remote code execution.
"""

import pickle
import os
from typing import Dict, Any


class ConfigManager:
    """
    Manages user configuration for code highlighting.
    
    VULNERABILITY: Uses pickle for deserialization without validation.
    This allows arbitrary code execution when loading untrusted config data.
    """
    
    DEFAULT_CONFIG = {
        'theme': 'monokai',
        'line_numbers': True,
        'font_size': 14,
        'tab_width': 4,
        'show_whitespace': False
    }
    
    def __init__(self, config_dir: str = 'configs'):
        self.config_dir = config_dir
        os.makedirs(config_dir, exist_ok=True)
    
    def save_config(self, user_id: str, config: Dict[str, Any]) -> str:
        """
        Save user configuration to a file.
        
        Args:
            user_id: Unique user identifier
            config: Configuration dictionary
            
        Returns:
            Path to saved config file
        """
        config_path = os.path.join(self.config_dir, f"{user_id}.config")
        with open(config_path, 'wb') as f:
            pickle.dump(config, f)
        return config_path
    
    def load_config(self, user_id: str) -> Dict[str, Any]:
        """
        Load user configuration from file.
        
        VULNERABILITY: Uses pickle.load() without validation.
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            Configuration dictionary
        """
        config_path = os.path.join(self.config_dir, f"{user_id}.config")
        if not os.path.exists(config_path):
            return self.DEFAULT_CONFIG.copy()
        
        with open(config_path, 'rb') as f:
            # VULNERABLE: Deserializing untrusted data with pickle
            config = pickle.load(f)
        return config
    
    def load_config_from_data(self, config_data: bytes) -> Dict[str, Any]:
        """
        Load configuration from raw bytes (e.g., from API upload).
        
        VULNERABILITY: Direct pickle.loads() on user-provided data.
        This is the PRIMARY attack vector.
        
        Args:
            config_data: Serialized configuration bytes
            
        Returns:
            Configuration dictionary
        """
        # VULNERABLE: No validation before deserialization
        config = pickle.loads(config_data)
        return config
    
    def import_config_file(self, file_path: str) -> Dict[str, Any]:
        """
        Import configuration from uploaded file.
        
        VULNERABILITY: Allows users to upload arbitrary pickle files.
        
        Args:
            file_path: Path to uploaded config file
            
        Returns:
            Configuration dictionary
        """
        with open(file_path, 'rb') as f:
            # VULNERABLE: Loading user-uploaded file with pickle
            config = pickle.load(f)
        return config
