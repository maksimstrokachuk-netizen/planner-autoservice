"""Тести сервісу, подій та історії команд."""

from pathlib import Path

import pytest

from planner.adapters import ForeignRecord
from planner.events import EventCounter
from planner.models import Item
from planner.service import PlannerService
from tests.variant import RAW_ITEMS


def test_add_and_undo(service: PlannerService, counter: EventCounter) -> None:
    item = service.add(Item.from_line(RAW_ITEMS[0]))
    assert item.id == 1 and counter.counts["added"] == 1
    assert service.undo() and service.items(lambda xs: xs) == []


def test_redo(service: PlannerService) -> None:
    service.add(Item.from_line(RAW_ITEMS[0]))
    service.undo()
    assert service.redo()


def test_new_action_clears_redo(service: PlannerService) -> None:
    service.add(Item.from_line(RAW_ITEMS[0]))
    service.undo()
    service.add(Item.from_line(RAW_ITEMS[1]))
    assert not service.redo()


def test_history_empty(service: PlannerService) -> None:
    assert not service.undo() and not service.redo()


def test_export(service: PlannerService) -> None:
    service.add(Item.from_line(RAW_ITEMS[0]))
    assert service.export("csv", lambda xs: xs)


@pytest.mark.parametrize("n", range(1, 6))
def test_multiple_adds(service: PlannerService, n: int) -> None:
    for i in range(n):
        service.add(Item.from_line(RAW_ITEMS[i]))
    assert len(service.items(lambda xs: xs)) == n


def test_complete(service: PlannerService) -> None:
    item = service.add(Item.from_line(RAW_ITEMS[0]))
    assert item.id is not None
    assert service.complete(item.id).status.value == "done"


def test_cancel(service: PlannerService) -> None:
    item = service.add(Item.from_line(RAW_ITEMS[0]))
    assert item.id is not None
    assert service.cancel(item.id).status.value == "cancelled"


def test_adapter_conversion() -> None:
    from planner.adapters import ForeignTrackerClient, TrackerAdapter

    record: ForeignRecord = {
        "name": "Ремонт",
        "group": "ремонт",
        "qty": "12,5",
        "state": 0,
        "due": "15.10.2026",
        "labels": "терміново|гарантія",
    }
    item = TrackerAdapter(ForeignTrackerClient([record])).fetch()[0]
    assert item.amount == 12.5 and item.tags == {"терміново", "гарантія"}


def test_adapter_rejects_unknown_state() -> None:
    from planner.adapters import ForeignTrackerClient, TrackerAdapter

    record: ForeignRecord = {
        "name": "Ремонт",
        "group": "ремонт",
        "qty": "12",
        "state": 9,
        "due": "15.10.2026",
        "labels": "",
    }
    with pytest.raises(ValueError, match="невідомий стан"):
        TrackerAdapter(ForeignTrackerClient([record])).fetch()


def test_repository_decorators() -> None:
    from planner.decorators import CachingRepository, LoggingRepository
    from planner.storage import MemoryRepository

    log: list[str] = []
    logged = LoggingRepository(MemoryRepository(), log)
    cached = CachingRepository(logged)
    cached.add(Item.from_line(RAW_ITEMS[0]))
    assert cached.list() and cached.list()
    assert cached.hits == 1 and cached.misses == 1
    assert "add #1" in log and "list" in log


def test_templates() -> None:
    from planner.templates import TemplateRegistry

    registry = TemplateRegistry()
    registry.register("base", Item.from_line(RAW_ITEMS[0]))
    copy = registry.create("base", title="Інший запис")
    assert copy.title == "Інший запис" and registry.names() == ["base"]
    with pytest.raises(ValueError, match="невідомий шаблон"):
        registry.create("missing")


def test_sync_between_repositories() -> None:
    from planner.storage import MemoryRepository
    from planner.sync import copy_items, snapshot

    source = MemoryRepository()
    target = MemoryRepository()
    source.add(Item.from_line(RAW_ITEMS[0]))
    assert copy_items(source, target) == {1: 1}
    assert snapshot(source) == snapshot(target)


def test_parallel_helpers(tmp_path: Path) -> None:
    from planner.models import Item
    from planner.parallel import (
        SafeCounter,
        count_in_threads,
        export_all,
        totals_by_category,
    )
    from tests.variant import RAW_ITEMS

    items = [Item.from_line(line) for line in RAW_ITEMS[:2]]
    counter = SafeCounter()
    assert count_in_threads(counter, 3, 10) == 30
    files = export_all(items, ("csv", "json"), tmp_path)
    assert len(files) == 2 and (tmp_path / "items.csv").exists()
    assert totals_by_category(items, 1)


def test_rest_server_repository() -> None:
    from planner.rest import USER_AGENT, RestRepository
    from planner.server import start_server
    from planner.storage import MemoryRepository

    server = start_server(MemoryRepository())
    repo = RestRepository(server.base_url)
    try:
        item = repo.add(Item.from_line(RAW_ITEMS[0]))
        assert item.id == 1
        fetched = repo.get(1)
        assert fetched is not None and fetched.title == item.title
        assert repo.get(999) is None
        assert len(repo.list()) == 1
        assert repo.filter(item.status)
        item.title = "Оновлено"
        repo.update(item)
        fetched = repo.get(1)
        assert fetched is not None and fetched.title == "Оновлено"
        assert repo.delete(1) and not repo.delete(1)
        assert USER_AGENT == "planner/1.0.0"
    finally:
        repo.close()
        server.stop()
