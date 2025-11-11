"""Logging utilities for Quant Digest."""
from __future__ import annotations

import logging
from pathlib import Path

from .dates import today


def configure_logging(output_dir: Path) -> None:
    """Configure logging for the application."""
    output_dir.mkdir(parents=True, exist_ok=True)
    log_file = output_dir / f"quant_digest_{today()}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(),
        ],
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
