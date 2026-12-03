from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterable

from dotenv import load_dotenv


TRUE_VALUES = {"1", "true", "yes", "on", "y"}
FALSE_VALUES = {"0", "false", "no", "off", "n"}


def load_environment() -> None:
    """Load the project-root .env without overriding process environment."""
    project_root = Path(os.getenv("DJANGO_BASE_DIR", Path.cwd())).expanduser().resolve()
    load_dotenv(dotenv_path=project_root / ".env", override=False)


def env(name: str, default: Any = None, *, required: bool = False) -> Any:
    value = os.getenv(name)
    if value is None or value == "":
        if required:
            raise RuntimeError(f"Required environment variable {name!r} is missing.")
        return default
    return value


def env_bool(name: str, default: bool = False) -> bool:
    value = env(name)
    if value is None:
        return default
    value = str(value).strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise ValueError(f"{name} must be a boolean value, got {value!r}.")


def env_int(name: str, default: int) -> int:
    value = env(name)
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer, got {value!r}.") from exc


def env_list(name: str, default: Iterable[str] | None = None) -> list[str]:
    value = env(name)
    if value is None:
        return list(default or [])
    return [item.strip() for item in str(value).split(",") if item.strip()]


def env_path(name: str, default: Path) -> Path:
    return Path(env(name, str(default))).expanduser().resolve()
