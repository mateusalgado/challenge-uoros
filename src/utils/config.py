"""
Config - SDTI configuration management
Loads configurations from files and environment variables
"""

import os
import json
import yaml
from typing import Dict, Any, Optional, List
from pathlib import Path
import logging


def load_config(config_file: str = "config.yaml") -> Dict[str, Any]:
    """
    Loads configurations from file and environment variables.
    
    Args:
        config_file: Path to configuration file
        
    Returns:
        Dict with loaded configurations
    """
    config = {}
    
    # Default configurations
    default_config = {
        "api": {
            "host": "0.0.0.0",
            "port": 8000,
            "debug": False
        },
        "database": {
            "host": "localhost",
            "port": 5432,
            "name": "sdti",
            "user": "sdti_user",
            "password": "sdti_password"
        },
        "connectors": {
            "sage50": {
                "type": "sage50",
                "dsn": "Sage50",
                "database": "",
                "username": "",
                "password": ""
            },
            "bank": {
                "type": "bank",
                "api_url": "",
                "api_key": "",
                "csv_path": "",
                "bank_name": "Unknown"
            },
            "excel": {
                "type": "excel",
                "file_path": "",
                "sheet_name": 0,
                "data_type": "historical"
            }
        },
        "events": {
            "log_file": "events.log",
            "enable_metrics": True
        },
        "logging": {
            "level": "INFO",
            "file": "sdti.log",
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        }
    }
    
    # Load configuration file if it exists
    config_path = Path(config_file)
    if config_path.exists():
        try:
            if config_path.suffix.lower() == '.json':
                with open(config_path, 'r') as f:
                    file_config = json.load(f)
            elif config_path.suffix.lower() in ['.yaml', '.yml']:
                with open(config_path, 'r') as f:
                    file_config = yaml.safe_load(f)
            else:
                raise ValueError(f"Unsupported file format: {config_path.suffix}")
            
            # Merge with default configurations
            config = _merge_configs(default_config, file_config)
            
        except Exception as e:
            logging.warning(f"Error loading configuration file: {e}")
            config = default_config
    else:
        config = default_config
    
    # Override with environment variables
    config = _apply_env_overrides(config)
    
    return config


def _merge_configs(default: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merges configurations, with override having priority.
    
    Args:
        default: Default configurations
        override: Override configurations
        
    Returns:
        Dict with merged configurations
    """
    result = default.copy()
    
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_configs(result[key], value)
        else:
            result[key] = value
    
    return result


def _apply_env_overrides(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Applies environment variable overrides.
    
    Args:
        config: Base configurations
        
    Returns:
        Dict with updated configurations
    """
    # Mapping of environment variables to configuration keys
    env_mappings = {
        "SDTI_API_HOST": ("api", "host"),
        "SDTI_API_PORT": ("api", "port"),
        "SDTI_API_DEBUG": ("api", "debug"),
        "SDTI_DB_HOST": ("database", "host"),
        "SDTI_DB_PORT": ("database", "port"),
        "SDTI_DB_NAME": ("database", "name"),
        "SDTI_DB_USER": ("database", "user"),
        "SDTI_DB_PASSWORD": ("database", "password"),
        "SDTI_SAGE50_DSN": ("connectors", "sage50", "dsn"),
        "SDTI_SAGE50_DATABASE": ("connectors", "sage50", "database"),
        "SDTI_SAGE50_USERNAME": ("connectors", "sage50", "username"),
        "SDTI_SAGE50_PASSWORD": ("connectors", "sage50", "password"),
        "SDTI_BANK_API_URL": ("connectors", "bank", "api_url"),
        "SDTI_BANK_API_KEY": ("connectors", "bank", "api_key"),
        "SDTI_BANK_CSV_PATH": ("connectors", "bank", "csv_path"),
        "SDTI_BANK_NAME": ("connectors", "bank", "bank_name"),
        "SDTI_EXCEL_FILE_PATH": ("connectors", "excel", "file_path"),
        "SDTI_EXCEL_SHEET_NAME": ("connectors", "excel", "sheet_name"),
        "SDTI_EXCEL_DATA_TYPE": ("connectors", "excel", "data_type"),
        "SDTI_LOG_LEVEL": ("logging", "level"),
        "SDTI_LOG_FILE": ("logging", "file")
    }
    
    for env_var, config_path in env_mappings.items():
        env_value = os.getenv(env_var)
        if env_value is not None:
            _set_nested_value(config, config_path, env_value)
    
    return config


def _set_nested_value(config: Dict[str, Any], path: tuple, value: Any):
    """
    Sets value in nested dictionary path.
    
    Args:
        config: Configuration dictionary
        path: Tuple with path (ex: ("api", "host"))
        value: Value to be set
    """
    current = config
    
    # Navigate to second to last level
    for key in path[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]
    
    # Set value at last level
    key = path[-1]
    
    # Convert types based on original value
    if key in current:
        original_type = type(current[key])
        if original_type == bool:
            current[key] = value.lower() in ('true', '1', 'yes', 'on')
        elif original_type == int:
            try:
                current[key] = int(value)
            except ValueError:
                pass
        elif original_type == float:
            try:
                current[key] = float(value)
            except ValueError:
                pass
        else:
            current[key] = value
    else:
        current[key] = value


def get_connector_config(connector_name: str) -> Dict[str, Any]:
    """
    Gets configuration of a specific connector.
    
    Args:
        connector_name: Connector name
        
    Returns:
        Dict with connector configuration
    """
    config = load_config()
    return config.get("connectors", {}).get(connector_name, {})


def get_database_config() -> Dict[str, Any]:
    """
    Gets database configuration.
    
    Returns:
        Dict with database configuration
    """
    config = load_config()
    return config.get("database", {})


def get_api_config() -> Dict[str, Any]:
    """
    Gets API configuration.
    
    Returns:
        Dict with API configuration
    """
    config = load_config()
    return config.get("api", {})


def save_config(config: Dict[str, Any], config_file: str = "config.yaml"):
    """
    Saves configurations to file.
    
    Args:
        config: Configurations to be saved
        config_file: File path
    """
    try:
        config_path = Path(config_file)
        
        if config_path.suffix.lower() == '.json':
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2)
        elif config_path.suffix.lower() in ['.yaml', '.yml']:
            with open(config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False, indent=2)
        else:
            raise ValueError(f"Unsupported file format: {config_path.suffix}")
        
        logging.info(f"Configurations saved to: {config_file}")
        
    except Exception as e:
        logging.error(f"Error saving configurations: {e}")
        raise


def validate_config(config: Dict[str, Any]) -> List[str]:
    """
    Validates configurations and returns list of errors.
    
    Args:
        config: Configurations to be validated
        
    Returns:
        List of errors found
    """
    errors = []
    
    # Validate required configurations
    required_sections = ["api", "database", "connectors"]
    for section in required_sections:
        if section not in config:
            errors.append(f"Required section missing: {section}")
    
    # Validate API configurations
    api_config = config.get("api", {})
    if "port" in api_config:
        try:
            port = int(api_config["port"])
            if not (1 <= port <= 65535):
                errors.append("API port must be between 1 and 65535")
        except ValueError:
            errors.append("API port must be an integer")
    
    # Validate database configurations
    db_config = config.get("database", {})
    required_db_fields = ["host", "port", "name", "user", "password"]
    for field in required_db_fields:
        if not db_config.get(field):
            errors.append(f"Required database field missing: {field}")
    
    # Validate connectors
    connectors = config.get("connectors", {})
    for name, connector_config in connectors.items():
        if "type" not in connector_config:
            errors.append(f"Connector type missing for: {name}")
    
    return errors
