"""Structured logging setup for EyeQ 2.0."""

import logging
import sys


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Configure root logger with consistent formatting."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )
    return logging.getLogger("eyeq")
