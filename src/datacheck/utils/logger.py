"""Central logging configuration loader."""

from __future__ import annotations

import logging
import logging.config
from pathlib import Path

import yaml

LOG_CONFIG_PATH = Path(__file__).resolve(
).parents[2] / "config" / "logging.yaml"


def configure_logging() -> None:
    """Configure logging via YAML definition."""
    if LOG_CONFIG_PATH.exists():
        with LOG_CONFIG_PATH.open("r", encoding="utf-8") as stream:
            config = yaml.safe_load(stream)
        logging.config.dictConfig(config)
    else:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        )
