"""Тести конфігурації та каталогів даних."""

from pathlib import Path

import pytest

from planner.config import DEFAULTS, ConfigError, data_dir, load_settings
from tests.variant import TODAY


@pytest.mark.parametrize(
    "platform,key,value",
    [
        ("linux", "XDG_DATA_HOME", "/tmp/a"),
        ("darwin", "XDG_DATA_HOME", "/tmp/b"),
        ("win32", "LOCALAPPDATA", "C:/Data"),
    ],
)
def test_data_dir(platform: str, key: str, value: str) -> None:
    assert data_dir({key: value}, platform).as_posix().startswith(value)


def test_data_dir_default_linux() -> None:
    assert data_dir({}, "linux").name == "planner"


def test_data_dir_default_windows() -> None:
    assert data_dir({}, "win32").parts[-2:] == ("Local", "planner")


def test_settings_fixed_date(env: dict[str, str]) -> None:
    assert load_settings({}, env).today == TODAY


def test_default_path_in_data_dir(env: dict[str, str]) -> None:
    assert (
        load_settings({}, env).path
        == Path(env["LOCALAPPDATA"]) / "planner" / "planner.db"
    )


def test_json_default_path(env: dict[str, str]) -> None:
    assert load_settings({"storage": "json"}, env).path.name == "planner.json"


@pytest.mark.parametrize("storage", ["memory", "json", "sqlite"])
def test_storage_choices(env: dict[str, str], storage: str) -> None:
    assert load_settings({"storage": storage}, env).storage == storage


def test_bad_storage_rejected(env: dict[str, str]) -> None:
    with pytest.raises(ConfigError, match="storage"):
        load_settings({"storage": "bad"}, env)


def test_default_has_empty_path() -> None:
    assert DEFAULTS["path"] == ""


def test_cli_precedence(env: dict[str, str]) -> None:
    assert load_settings({"storage": "memory"}, env).storage == "memory"


def test_none_cli_is_ignored(env: dict[str, str]) -> None:
    assert load_settings({"storage": None}, env).storage == "sqlite"
