"""Спільні фікстури для тестів планувальника."""

import io
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import NamedTuple

import pytest

from planner.cli import main
from planner.database import SqliteRepository
from planner.events import EVENTS, EventBus, EventCounter
from planner.models import Item
from planner.rest import RestRepository
from planner.server import PlannerApi, start_server
from planner.service import PlannerService
from planner.storage import JsonRepository, MemoryRepository, Repository
from tests.variant import BAD_LINE, HISTORY_SIZE, RAW_ITEMS, TODAY


class CliResult(NamedTuple):
    """Результат запуску CLI."""

    code: int
    out: str
    err: str


RunCli = Callable[..., CliResult]


@pytest.fixture
def items() -> list[Item]:
    """Повертає свіжі записи варіанта."""
    return [Item.from_line(line) for line in RAW_ITEMS]


@pytest.fixture(scope="session")
def api() -> Iterator[PlannerApi]:
    """Один навчальний REST-сервер на весь запуск тестів."""
    server = start_server(MemoryRepository())
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture(params=["memory", "json", "sqlite", "rest"])
def repo(
    request: pytest.FixtureRequest, tmp_path: Path
) -> Iterator[Repository]:
    """Надає чотири ізольовані реалізації Repository."""
    kind = str(request.param)
    if kind == "memory":
        yield MemoryRepository()
    elif kind == "json":
        yield JsonRepository(tmp_path / "items.json")
    elif kind == "sqlite":
        db = SqliteRepository(tmp_path / "items.db")
        try:
            yield db
        finally:
            db.close()
    else:
        server = request.getfixturevalue("api")
        server.repo = MemoryRepository()
        client = RestRepository(server.base_url)
        try:
            yield client
        finally:
            client.close()


@pytest.fixture
def counter() -> EventCounter:
    """Лічильник подій."""
    return EventCounter()


@pytest.fixture
def service(counter: EventCounter) -> PlannerService:
    """Сервіс із підписаним лічильником подій."""
    bus = EventBus()
    for event in EVENTS:
        bus.subscribe(event, counter)
    return PlannerService(MemoryRepository(), bus, HISTORY_SIZE)


@pytest.fixture
def data_file(tmp_path: Path) -> Path:
    """Файл імпорту з одним некоректним рядком наприкінці."""
    path = tmp_path / "items.txt"
    path.write_text("\n".join([*RAW_ITEMS, BAD_LINE]) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def env(tmp_path: Path) -> dict[str, str]:
    """Ізольоване середовище та фіксована дата."""
    data = str(tmp_path / "data")
    return {
        "XDG_DATA_HOME": data,
        "LOCALAPPDATA": data,
        "PLANNER_TODAY": TODAY.isoformat(),
    }


@pytest.fixture
def cli(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    env: dict[str, str],
) -> RunCli:
    """Запускає CLI в поточному процесі та повертає код і потоки."""

    def run(*argv: str, answer: str = "") -> CliResult:
        monkeypatch.setattr("sys.stdin", io.StringIO(answer))
        try:
            code = main(list(argv), env)
        except SystemExit as error:
            code = error.code if isinstance(error.code, int) else 1
        captured = capsys.readouterr()
        return CliResult(int(code), captured.out, captured.err)

    return run
