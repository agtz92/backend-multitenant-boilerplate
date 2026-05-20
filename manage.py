#!/usr/bin/env python
"""Django command-line entry point."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    _load_dotenv(base_dir)

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Make sure it's installed and on PYTHONPATH "
            "(run `uv sync` first)."
        ) from exc
    execute_from_command_line(sys.argv)


def _load_dotenv(base_dir: Path) -> None:
    """Load .env.<APP_ENV> then .env (later does not override earlier)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return

    app_env = os.environ.get("APP_ENV", "local")
    env_specific = base_dir / f".env.{app_env}"
    if env_specific.exists():
        load_dotenv(env_specific, override=False)
    generic = base_dir / ".env"
    if generic.exists():
        load_dotenv(generic, override=False)


if __name__ == "__main__":
    main()
