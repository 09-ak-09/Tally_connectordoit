"""Logging configuration and utilities"""

import sys
from pathlib import Path
from loguru import logger
from app.config import settings

# Remove default handler
logger.remove()

# Create logs directory
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

# Console handler with custom format
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level=settings.app.log_level,
    colorize=True
)

# File handler for all logs
logger.add(
    log_dir / "tally_connector.log",
    rotation="10 MB",
    retention="7 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG"
)

# File handler for errors only
logger.add(
    log_dir / "errors.log",
    rotation="10 MB",
    retention="30 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="ERROR",
    backtrace=True,
    diagnose=True
)

# Sync specific logger
sync_logger = logger.bind(name="sync")
sync_logger.add(
    log_dir / "sync.log",
    rotation="10 MB",
    retention="7 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {extra[name]} - {message}",
    filter=lambda record: record["extra"].get("name") == "sync"
)

# Export logger instance
__all__ = ["logger", "sync_logger"]