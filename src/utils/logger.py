"""Logging configuration for NewsRader"""

import logging
import sys
from pathlib import Path


def setup_logger(name: str = "NewsRader", log_level: int = logging.INFO) -> logging.Logger:
    """
    Set up and configure logger with console and file handlers.
    
    Args:
        name: Logger name
        log_level: Logging level
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    
    # Avoid adding duplicate handlers
    if logger.handlers:
        return logger
    
    # Create formatters
    console_format = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    file_format = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s - %(filename)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler with colors (using rich if available)
    try:
        from rich.logging import RichHandler
        console_handler = RichHandler(
            rich_tracebacks=True,
            markup=True,
            show_time=True,
            show_path=False
        )
        console_handler.setFormatter(console_format)
    except ImportError:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(console_format)
    
    # Add handlers to the root logger so all child loggers (including src.*) can use them
    root_logger = logging.getLogger()
    root_logger.addHandler(console_handler)
    root_logger.setLevel(log_level)
    
    # Also set up src logger specifically
    src_logger = logging.getLogger('src')
    src_logger.setLevel(log_level)
    src_logger.propagate = True  # Propagate to root logger handlers

    # File handler
    try:
        log_dir = Path("data/logs")
        log_dir.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_dir / "newsradar.log", encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)  # Log everything to file
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
        root_logger.addHandler(file_handler)  # Also add to root logger
        
        # Error-only file handler
        error_handler = logging.FileHandler(log_dir / "error.log", encoding='utf-8')
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(file_format)
        logger.addHandler(error_handler)
        
    except Exception as e:
        logger.warning(f"Failed to set up file logging: {e}")
    
    return logger


# Create default logger instance
logger = setup_logger()
