"""Наскрізні тести командного інтерфейсу."""

from pathlib import Path

import pytest

from tests.conftest import RunCli


def test_version(cli: RunCli) -> None:
    assert cli("--version").out.strip() == "planner 1.0.0"


def test_help(cli: RunCli) -> None:
    assert cli("--help").code == 0


@pytest.mark.parametrize("command", ["done", "cancel", "reopen"])
def test_change_commands(cli: RunCli, data_file: Path, command: str) -> None:
    cli("import", str(data_file))
    if command == "done":
        cli("done", "1")
        result = cli("done", "1")
        assert result.code == 1
    elif command == "reopen":
        cli("done", "1")
        result = cli("reopen", "1")
        assert result.code == 0
    else:
        result = cli("cancel", "1")
        assert result.code == 0


def test_import_bad_line(
    cli: RunCli, data_file: Path, env: dict[str, str]
) -> None:
    result = cli("import", str(data_file))
    assert "пропущено: 1" in result.out


def test_add_and_list(cli: RunCli) -> None:
    assert cli("add", "Тест", "-c", "інше", "-a", "5").code == 0
    assert "Тест" in cli("list").out


def test_stats(cli: RunCli, data_file: Path) -> None:
    cli("import", str(data_file))
    assert "Записів:" in cli("stats").out


def test_export(cli: RunCli) -> None:
    cli("add", "Тест", "-c", "інше", "-a", "5")
    assert "Тест" in cli("export", "csv").out


def test_missing_remove(cli: RunCli) -> None:
    assert cli("remove", "999", "--yes").code == 1


def test_invalid_args(cli: RunCli) -> None:
    assert cli("unknown").code == 2


def test_empty_list(cli: RunCli) -> None:
    assert cli("list").code == 0


def test_database_created_in_data_dir(
    cli: RunCli, env: dict[str, str]
) -> None:
    cli("add", "Тест", "-c", "інше", "-a", "5")
    from pathlib import Path

    assert (Path(env["LOCALAPPDATA"]) / "planner" / "planner.db").exists()


@pytest.mark.parametrize("n", range(1, 6))
def test_add_many(cli: RunCli, n: int) -> None:
    for i in range(n):
        assert cli("add", f"Запис {i}", "-c", "тест", "-a", "10").code == 0
