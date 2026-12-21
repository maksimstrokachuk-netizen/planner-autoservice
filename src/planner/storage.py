"""Абстрактні фабрики сховищ memory, json та sqlite."""

import copy
import json
from pathlib import Path
from typing import Protocol

from planner.database import SqliteStorageFactory
from planner.models import Item


class Repository(Protocol):
    """Інтерфейс сховища записів."""

    def add(self, item: Item) -> Item: ...

    def get(self, item_id: int) -> Item | None: ...

    def update(self, item: Item) -> None: ...

    def delete(self, item_id: int) -> bool: ...

    def list(self) -> list[Item]: ...


class Backup(Protocol):
    """Інтерфейс резервного копіювання."""

    def make_backup(self, items: list[Item]) -> str: ...


class MemoryRepository:
    """Сховище записів у пам'яті процесу."""

    def __init__(self) -> None:
        self._items: dict[int, Item] = {}

    def add(self, item: Item) -> Item:
        stored = copy.deepcopy(item)
        new_id = max(self._items, default=0) + 1
        stored.id = new_id
        self._items[new_id] = stored
        return copy.deepcopy(stored)

    def get(self, item_id: int) -> Item | None:
        return copy.deepcopy(self._items.get(item_id))

    def update(self, item: Item) -> None:
        item_id = item.id
        if item_id is None or item_id not in self._items:
            raise KeyError(f"запис #{item_id} не знайдено")
        self._items[item_id] = copy.deepcopy(item)

    def delete(self, item_id: int) -> bool:
        return self._items.pop(item_id, None) is not None

    def list(self) -> list[Item]:
        return [copy.deepcopy(item) for item in self._items.values()]


class JsonRepository:
    """Сховище записів у JSON-файлі."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def _load(self) -> dict[int, Item]:
        if not self.path.exists():
            return {}
        raw_records = json.loads(self.path.read_text(encoding="utf-8"))
        items: dict[int, Item] = {}
        for record in raw_records:
            item = Item.from_dict(record)
            item_id = item.id
            if item_id is None:
                raise ValueError("у JSON-записі відсутній id")
            items[item_id] = item
        return items

    def _save(self, items: dict[int, Item]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        records = [item.to_dict() for item in items.values()]
        self.path.write_text(
            json.dumps(records, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add(self, item: Item) -> Item:
        items = self._load()
        stored = copy.deepcopy(item)
        new_id = max(items, default=0) + 1
        stored.id = new_id
        items[new_id] = stored
        self._save(items)
        return copy.deepcopy(stored)

    def get(self, item_id: int) -> Item | None:
        return copy.deepcopy(self._load().get(item_id))

    def update(self, item: Item) -> None:
        items = self._load()
        item_id = item.id
        if item_id is None or item_id not in items:
            raise KeyError(f"запис #{item_id} не знайдено")
        items[item_id] = copy.deepcopy(item)
        self._save(items)

    def delete(self, item_id: int) -> bool:
        items = self._load()
        existed = items.pop(item_id, None) is not None
        if existed:
            self._save(items)
        return existed

    def list(self) -> list[Item]:
        return [copy.deepcopy(item) for item in self._load().values()]


class MemoryBackup:
    """Зберігає знімки записів у пам'яті."""

    def __init__(self) -> None:
        self.snapshots: list[list[Item]] = []

    def make_backup(self, items: list[Item]) -> str:
        self.snapshots.append(copy.deepcopy(items))
        return f"пам'ять: знімок №{len(self.snapshots)}, записів {len(items)}"


class JsonBackup:
    """Записує резервну копію у файл із суфіксом .backup.json."""

    def __init__(self, path: Path) -> None:
        self.path = path.with_name(path.stem + ".backup.json")

    def make_backup(self, items: list[Item]) -> str:
        records = [item.to_dict() for item in items]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(records, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return f"файл {self.path.name}, записів {len(items)}"


class StorageFactory(Protocol):
    """Інтерфейс абстрактної фабрики сховища та резервної копії."""

    def create_repository(self) -> Repository: ...

    def create_backup(self) -> Backup: ...


class MemoryStorageFactory:
    """Створює продукти сімейства зберігання в пам'яті."""

    def create_repository(self) -> Repository:
        return MemoryRepository()

    def create_backup(self) -> Backup:
        return MemoryBackup()


class JsonStorageFactory:
    """Створює продукти сімейства зберігання у JSON-файлах."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def create_repository(self) -> Repository:
        return JsonRepository(self.path)

    def create_backup(self) -> Backup:
        return JsonBackup(self.path)


def create_storage(kind: str, path: Path | None = None) -> StorageFactory:
    """Повертає фабрику сімейства memory, json або sqlite."""
    if kind == "memory":
        return MemoryStorageFactory()
    if kind == "json":
        if path is None:
            raise ValueError("для сховища json потрібен шлях до файлу")
        return JsonStorageFactory(path)
    if kind == "sqlite":
        if path is None:
            raise ValueError("для сховища sqlite потрібен шлях до файлу")
        return SqliteStorageFactory(path)
    raise ValueError(f"невідоме сховище: {kind!r}")
