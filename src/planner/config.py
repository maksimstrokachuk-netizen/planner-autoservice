"""Збирання, перевірка та пріоритизація налаштувань planner."""

import sys
import tomllib
from collections import ChainMap
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Final

ENV_PREFIX: Final = "PLANNER_"
STORAGES: Final = ("memory", "json", "sqlite")
LEVELS: Final = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
FORMATS: Final = ("csv", "json", "md")
LAYERS: Final = ("cli", "env", "file", "defaults")
DEFAULTS: Final[dict[str, str]] = {
    "storage": "sqlite",
    "path": "",
    "log_level": "WARNING",
    "log_file": "",
    "today": "",
    "export_format": "csv",
}


class ConfigError(ValueError):
    """Помилка значення або синтаксису конфігурації."""


@dataclass(frozen=True)
class Settings:
    """Незмінний об'єкт перевірених налаштувань застосунку."""

    storage: str
    path: Path
    log_level: str
    log_file: Path | None
    today: date
    export_format: str


def from_file(path: Path) -> dict[str, str]:
    """Читає таблицю [planner] з TOML та відхиляє невідомі ключі."""
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
    except FileNotFoundError:
        raise ConfigError(f"файл налаштувань не знайдено: {path}") from None
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path.name}: {error}") from None
    table = data.get("planner", {})
    if not isinstance(table, dict):
        raise ConfigError(f"{path.name}: очікується таблиця [planner]")
    unknown = sorted(set(table) - set(DEFAULTS))
    if unknown:
        raise ConfigError(
            f"невідомі параметри у {path.name}: {', '.join(unknown)}"
        )
    return {str(key): str(value) for key, value in table.items()}


def from_env(environ: Mapping[str, str]) -> dict[str, str]:
    """Вибирає з оточення лише змінні з префіксом PLANNER_."""
    return {
        key: environ[f"{ENV_PREFIX}{key.upper()}"]
        for key in DEFAULTS
        if f"{ENV_PREFIX}{key.upper()}" in environ
    }


def collect(
    cli: Mapping[str, object], environ: Mapping[str, str]
) -> ChainMap[str, str]:
    """Об'єднує CLI, середовище, TOML і типові значення за пріоритетом."""
    given = {
        key: str(value)
        for key, value in cli.items()
        if key in DEFAULTS and value is not None
    }
    config_value = cli.get("config") or environ.get("PLANNER_CONFIG")
    file_layer = from_file(Path(str(config_value))) if config_value else {}
    return ChainMap(given, from_env(environ), file_layer, dict(DEFAULTS))


def source_of(layers: ChainMap[str, str], key: str) -> str:
    """Повертає назву першого шару, у якому визначено ключ."""
    for name, layer in zip(LAYERS, layers.maps, strict=True):
        if key in layer:
            return name
    raise KeyError(key)


def _choice(
    layers: ChainMap[str, str], key: str, allowed: tuple[str, ...]
) -> str:
    """Перевіряє значення-перелік і повідомляє його джерело."""
    value = layers[key]
    normalized = value.upper() if key == "log_level" else value
    if normalized not in allowed:
        raise ConfigError(
            f"{key} = {value!r} ({source_of(layers, key)}): допустимо "
            f"{', '.join(allowed)}"
        )
    return normalized


def data_dir(environ: Mapping[str, str], platform: str = sys.platform) -> Path:
    """Повертає типовий каталог даних користувача."""
    if platform == "win32":
        base = Path(
            environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")
        )
    else:
        base = Path(
            environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")
        )
    return base / "planner"


def parse(
    layers: ChainMap[str, str], environ: Mapping[str, str] | None = None
) -> Settings:
    """Перетворює шари рядків на перевірений об'єкт Settings."""
    environ = {} if environ is None else environ
    text = layers["today"]
    if text:
        try:
            today = date.fromisoformat(text)
        except ValueError:
            raise ConfigError(
                f"today = {text!r} ({source_of(layers, 'today')}): "
                "потрібна дата РРРР-ММ-ДД"
            ) from None
    else:
        today = datetime.now(UTC).astimezone().date()
    log_file_text = layers["log_file"]
    return Settings(
        storage=_choice(layers, "storage", STORAGES),
        path=Path(layers["path"])
        if layers["path"]
        else data_dir(environ)
        / ("planner.json" if layers["storage"] == "json" else "planner.db"),
        log_level=_choice(layers, "log_level", LEVELS),
        log_file=Path(log_file_text) if log_file_text else None,
        today=today,
        export_format=_choice(layers, "export_format", FORMATS),
    )


def load_settings(
    cli: Mapping[str, object], environ: Mapping[str, str]
) -> Settings:
    """Збирає та перевіряє всі налаштування одним викликом."""
    return parse(collect(cli, environ), environ)
