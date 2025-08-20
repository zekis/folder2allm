"""
Configuration management for AnythingLLM Document Uploader.
"""

import json
import os
import sys
from pathlib import Path


class ConfigError(Exception):
    """Custom exception for configuration errors."""
    pass


class Config:
    """Configuration manager for the application."""
    
    def __init__(self, config_path="config.json"):
        """
        Initialize configuration from JSON file.
        
        Args:
            config_path (str): Path to the configuration file
            
        Raises:
            ConfigError: If configuration file is missing or invalid
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self._validate_config()
    
    def _load_config(self):
        """
        Load configuration from JSON file.
        
        Returns:
            dict: Configuration dictionary
            
        Raises:
            ConfigError: If file doesn't exist or contains invalid JSON
        """
        if not self.config_path.exists():
            raise ConfigError(
                f"Configuration file '{self.config_path}' not found. "
                f"Please copy 'config.json.example' to 'config.json' and update with your settings."
            )
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise ConfigError(f"Invalid JSON in configuration file: {e}")
        except Exception as e:
            raise ConfigError(f"Error reading configuration file: {e}")
    
    def _validate_config(self):
        """
        Validate required configuration parameters.
        
        Raises:
            ConfigError: If required parameters are missing or invalid
        """
        required_fields = ['api_url', 'api_key', 'supported_extensions']
        
        for field in required_fields:
            if field not in self.config:
                raise ConfigError(f"Missing required configuration field: '{field}'")
            
            if not self.config[field]:
                raise ConfigError(f"Configuration field '{field}' cannot be empty")
        
        # Validate API URL format
        api_url = self.config['api_url']
        if not api_url.startswith(('http://', 'https://')):
            raise ConfigError("API URL must start with 'http://' or 'https://'")
        
        # Validate supported extensions
        extensions = self.config['supported_extensions']
        if not isinstance(extensions, list) or not extensions:
            raise ConfigError("'supported_extensions' must be a non-empty list")
        
        for ext in extensions:
            if not isinstance(ext, str) or not ext.startswith('.'):
                raise ConfigError(f"Invalid file extension: '{ext}'. Extensions must start with '.'")
        
        # Set defaults for optional fields
        self.config.setdefault('max_file_size_mb', 50)
        self.config.setdefault('timeout_seconds', 30)
        
        # Validate numeric fields
        try:
            self.config['max_file_size_mb'] = float(self.config['max_file_size_mb'])
            self.config['timeout_seconds'] = int(self.config['timeout_seconds'])
        except (ValueError, TypeError):
            raise ConfigError("'max_file_size_mb' and 'timeout_seconds' must be numeric values")
        
        if self.config['max_file_size_mb'] <= 0:
            raise ConfigError("'max_file_size_mb' must be greater than 0")
        
        if self.config['timeout_seconds'] <= 0:
            raise ConfigError("'timeout_seconds' must be greater than 0")
    
    @property
    def api_url(self):
        """Get the API base URL."""
        return self.config['api_url'].rstrip('/')
    
    @property
    def api_key(self):
        """Get the API key."""
        return self.config['api_key']
    
    @property
    def supported_extensions(self):
        """Get the list of supported file extensions."""
        return self.config['supported_extensions']
    
    @property
    def max_file_size_mb(self):
        """Get the maximum file size in MB."""
        return self.config['max_file_size_mb']
    
    @property
    def max_file_size_bytes(self):
        """Get the maximum file size in bytes."""
        return int(self.config['max_file_size_mb'] * 1024 * 1024)
    
    @property
    def timeout_seconds(self):
        """Get the request timeout in seconds."""
        return self.config['timeout_seconds']
    
    def __str__(self):
        """String representation of configuration (without sensitive data)."""
        safe_config = self.config.copy()
        safe_config['api_key'] = '***HIDDEN***'
        return json.dumps(safe_config, indent=2)


def load_config(config_path="config.json"):
    """
    Convenience function to load configuration.
    
    Args:
        config_path (str): Path to the configuration file
        
    Returns:
        Config: Configuration instance
        
    Raises:
        ConfigError: If configuration is invalid
    """
    return Config(config_path)


if __name__ == "__main__":
    # Test configuration loading
    try:
        config = load_config()
        print("Configuration loaded successfully:")
        print(config)
    except ConfigError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)