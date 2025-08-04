"""
Logging configuration for QlikSense License Cleaner
"""

import logging
import logging.handlers
import os
from typing import Dict


def setup_logging(config: Dict) -> None:
    """
    Configure logging system based on configuration
    
    Args:
        config: Configuration dictionary
    """
    log_config = config.get('logging', {})
    
    # Default settings
    log_level = log_config.get('level', 'INFO').upper()
    log_file = log_config.get('file', 'logs/qlik_license_cleaner.log')
    log_format = log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    max_file_size = log_config.get('max_file_size', '10MB')
    backup_count = log_config.get('backup_count', 5)
    
    # Convert maximum file size
    size_multipliers = {'KB': 1024, 'MB': 1024*1024, 'GB': 1024*1024*1024}
    max_bytes = 10 * 1024 * 1024  # 10MB default
    
    if isinstance(max_file_size, str):
        for suffix, multiplier in size_multipliers.items():
            if max_file_size.upper().endswith(suffix):
                size_value = int(max_file_size[:-len(suffix)])
                max_bytes = size_value * multiplier
                break
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    # Configure formatter
    formatter = logging.Formatter(log_format)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler with rotation
    try:
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, log_level))
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
        
        # Initial log
        logging.info(f"Logging system configured - File: {log_file}, Level: {log_level}")
        
    except Exception as e:
        logging.error(f"Error configuring file log: {str(e)}")
        logging.warning("Continuing with console log only")


def get_logger(name: str) -> logging.Logger:
    """
    Get configured logger
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger
    """
    return logging.getLogger(name)