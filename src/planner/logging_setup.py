"""Налаштування журналювання та аудиту подій планувальника."""

import logging
import logging.config
from pathlib import Path
from typing import Any, Final

from planner.models import Item

SHORT_FORMAT: Final = "%(levelname)s %(name)s: %(message)s"
FULL_FORMAT: Final = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
MAX_BYTES: Final = 1_000_000
BACKUP_COUNT: Final = 3
audit = logging.getLogger("planner.audit")


def build_config(level: str, file: Path | None) -> dict[str, Any]:
    """Створює dictConfig для консолі та необов'язкового файлу з ротацією."""
    handlers: dict[str, dict[str, Any]] = {
        "console": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
            "level": level,
            "formatter": "short",
        }
    }
    if file is not None:
        handlers["file"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(file),
            "maxBytes": MAX_BYTES,
            "backupCount": BACKUP_COUNT,
            "encoding": "utf-8",
            "level": "DEBUG",
            "formatter": "full",
        }
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "short": {"format": SHORT_FORMAT},
            "full": {"format": FULL_FORMAT},
        },
        "handlers": handlers,
        "loggers": {
            "planner": {
                "level": "DEBUG",
                "handlers": sorted(handlers),
                "propagate": False,
            }
        },
    }


def setup_logging(level: str, file: Path | None = None) -> None:
    """Застосовує конфігурацію журналювання до пакета planner."""
    if file is not None:
        file.parent.mkdir(parents=True, exist_ok=True)
    logging.config.dictConfig(build_config(level, file))


def log_event(event: str, item: Item) -> None:
    """Записує подію шини аудиту з відкладеним форматуванням."""
    audit.info("%s №%s %s", event, item.id, item.title)
