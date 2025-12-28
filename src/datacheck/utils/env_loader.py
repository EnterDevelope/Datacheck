"""Utility helpers for loading environment variables."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

LOGGER = logging.getLogger(__name__)


def load_env_file(env_path: str | Path = ".env") -> Optional[Path]:
    """Load the dotenv file if it exists."""
    path = Path(env_path)
    project_root = Path(__file__).resolve().parents[3]
    dot_env = project_root / ".env"
    dot_env_local = project_root / ".env.local"
    candidates: list[Path] = []
    if str(path) == ".env":
        # Common convention: load base then local override (if present).
        candidates = [dot_env, dot_env_local]
    else:
        candidates = [path]

    loaded_any: Optional[Path] = None
    for candidate in candidates:
        if not candidate.exists():
            continue
        # .env.local should override values from .env (if both exist)
        override = candidate.name.endswith(".local")
        load_dotenv(candidate, override=override)
        loaded_any = candidate
        LOGGER.info("Loaded environment variables from %s (override=%s)", candidate, override)

    if not loaded_any:
        LOGGER.debug("No dotenv file found for requested path=%s", path)
        return None

    return loaded_any
