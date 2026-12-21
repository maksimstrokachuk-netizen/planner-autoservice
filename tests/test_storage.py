"""Контрактні тести сховищ."""

from dataclasses import replace
from pathlib import Path

import pytest

from planner.database import SCHEMA_VERSION, SqliteRepository
from planner.models import Item
from planner.storage import Repository
from tests.variant import RAW_ITEMS


@pytest.mark.parametrize("n", range(4), ids=["one", "two", "three", "four"])
def test_repository_contract(repo: Repository, n: int) -> None:
    item = Item.from_line(RAW_ITEMS[n])
    saved = repo.add(item)
    assert saved.id == 1
    fetched = repo.get(1)
    assert fetched is not None and fetched.title == item.title
    changed = replace(saved, title=saved.title + " X")
    repo.update(changed)
    fetched = repo.get(1)
    assert fetched is not None and fetched.title.endswith("X")
    assert [x.id for x in repo.list()] == [1]
    assert repo.delete(1) and repo.get(1) is None


def test_missing_get(repo: Repository) -> None:
    assert repo.get(999) is None


def test_missing_update_raises(repo: Repository) -> None:
    with pytest.raises(KeyError):
        repo.update(Item.from_line(RAW_ITEMS[0]))


def test_missing_delete(repo: Repository) -> None:
    assert repo.delete(999) is False


@pytest.mark.parametrize("count", range(1, 5))
def test_sequential_ids(repo: Repository, count: int) -> None:
    ids = [repo.add(Item.from_line(RAW_ITEMS[i])).id for i in range(count)]
    assert ids == list(range(1, count + 1))


def test_sqlite_schema_version(tmp_path: Path) -> None:
    db = SqliteRepository(tmp_path / "x.db")
    assert db.schema_version() == SCHEMA_VERSION
    db.close()


def test_sqlite_future_schema_rejected(tmp_path: Path) -> None:
    import sqlite3

    path = tmp_path / "future.db"
    c = sqlite3.connect(path)
    c.execute("PRAGMA user_version=99")
    c.close()
    with pytest.raises(ValueError, match="новіша за підтримувану"):
        SqliteRepository(path)


def test_json_persists(tmp_path: Path) -> None:
    from planner.storage import JsonRepository

    r = JsonRepository(tmp_path / "a.json")
    a = r.add(Item.from_line(RAW_ITEMS[0]))
    assert a.id is not None
    loaded = JsonRepository(r.path).get(a.id)
    assert loaded is not None and loaded.title == a.title


def test_sqlite_persists(tmp_path: Path) -> None:
    p = tmp_path / "a.db"
    r = SqliteRepository(p)
    a = r.add(Item.from_line(RAW_ITEMS[0]))
    r.close()
    r = SqliteRepository(p)
    assert a.id is not None
    loaded = r.get(a.id)
    assert loaded is not None and loaded.title == a.title
    r.close()
