"""
Logger - Logging configuration for SDTI
Unified logging system for all components
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional
import json
from datetime import datetime


class SDTILogger:
    """
    Custom logger for SDTI with specific formatting and handlers.
    """
    
    def __init__(self, name: str, level: str = "INFO", log_file: Optional[str] = None):
        """
        Initializes the SDTI logger.
        
        Args:
            name: Logger name
            level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_file: File to save logs (optional)
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, level.upper()))
        
        # Avoid handler duplication
        if not self.logger.handlers:
            self._setup_handlers(log_file)
    
    def _setup_handlers(self, log_file: Optional[str] = None):
        """Configures logger handlers."""
        # Default formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # File handler if specified
        if log_file:
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
    
    def debug(self, message: str, **kwargs):
        """Debug log."""
        self.logger.debug(self._format_message(message, **kwargs))
    
    def info(self, message: str, **kwargs):
        """Information log."""
        self.logger.info(self._format_message(message, **kwargs))
    
    def warning(self, message: str, **kwargs):
        """Warning log."""
        self.logger.warning(self._format_message(message, **kwargs))
    
    def error(self, message: str, **kwargs):
        """Error log."""
        self.logger.error(self._format_message(message, **kwargs))
    
    def critical(self, message: str, **kwargs):
        """Critical log."""
        self.logger.critical(self._format_message(message, **kwargs))
    
    def _format_message(self, message: str, **kwargs) -> str:
        """
        Formats message with additional context.
        
        Args:
            message: Base message
            **kwargs: Additional context
            
        Returns:
            Formatted message
        """
        if kwargs:
            context = json.dumps(kwargs, default=str, ensure_ascii=False)
            return f"{message} | Context: {context}"
        return message


class StructuredLogger:
    """
    Structured logger for JSON format logs.
    """
    
    def __init__(self, name: str, log_file: str):
        """
        Initializes the structured logger.
        
        Args:
            name: Logger name
            log_file: File to save logs
        """
        self.logger = logging.getLogger(f"{name}.structured")
        self.logger.setLevel(logging.INFO)
        
        if not self.logger.handlers:
            # JSON file handler
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5
            )
            file_handler.setLevel(logging.INFO)
            
            # JSON formatter
            json_formatter = JSONFormatter()
            file_handler.setFormatter(json_formatter)
            
            self.logger.addHandler(file_handler)
    
    def log(self, level: str, message: str, **context):
        """
        Structured log with context.
        
        Args:
            level: Log level
            message: Message
            **context: Additional context
        """
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "level": level.upper(),
            "message": message,
            "context": context
        }
        
        getattr(self.logger, level.lower())(json.dumps(log_data, ensure_ascii=False))


class JSONFormatter(logging.Formatter):
    """Formatter for JSON format logs."""
    
    def format(self, record):
        """Formats record as JSON."""
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add context if exists
        if hasattr(record, 'context'):
            log_data["context"] = record.context
        
        # Add exception if exists
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False)


def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    structured_log_file: Optional[str] = None
):
    """
    Configures global SDTI logging.
    
    Args:
        level: Global log level
        log_file: File for standard logs
        structured_log_file: File for structured logs
    """
    # Configure root logging
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))
    
    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Default formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper()))
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Configure specific loggers
    _configure_connector_loggers()
    _configure_api_loggers()
    
    # Initialization log
    logger = logging.getLogger(__name__)
    logger.info("SDTI logging system configured")


def _configure_connector_loggers():
    """Configures specific loggers for connectors."""
    connector_logger = logging.getLogger("connectors")
    connector_logger.setLevel(logging.DEBUG)
    
    # Specific handler for connectors
    connector_handler = logging.handlers.RotatingFileHandler(
        "logs/connectors.log",
        maxBytes=5*1024*1024,  # 5MB
        backupCount=3
    )
    connector_handler.setLevel(logging.DEBUG)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    connector_handler.setFormatter(formatter)
    
    connector_logger.addHandler(connector_handler)


def _configure_api_loggers():
    """Configures specific loggers for API."""
    api_logger = logging.getLogger("api")
    api_logger.setLevel(logging.INFO)
    
    # Specific handler for API
    api_handler = logging.handlers.RotatingFileHandler(
        "logs/api.log",
        maxBytes=5*1024*1024,  # 5MB
        backupCount=3
    )
    api_handler.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    api_handler.setFormatter(formatter)
    
    api_logger.addHandler(api_handler)


def get_logger(name: str) -> SDTILogger:
    """
    Gets SDTI logger instance.
    
    Args:
        name: Logger name
        
    Returns:
        SDTILogger instance
    """
    return SDTILogger(name)


def get_structured_logger(name: str, log_file: str) -> StructuredLogger:
    """
    Gets structured logger instance.
    
    Args:
        name: Logger name
        log_file: File for logs
        
    Returns:
        StructuredLogger instance
    """
    return StructuredLogger(name, log_file)


# Create logs directory if it doesn't exist
Path("logs").mkdir(exist_ok=True)
