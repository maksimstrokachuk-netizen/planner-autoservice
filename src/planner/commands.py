"""Команди зміни записів та історія undo/redo."""

from collections import deque
from typing import Protocol

from planner.models import Item, Status
from planner.storage import Repository


class Command(Protocol):
    """Інтерфейс команди з виконанням і скасуванням."""

    name: str

    def execute(self) -> Item:
        """Виконує команду та повертає змінений запис."""
        ...

    def undo(self) -> Item:
        """Скасовує команду та повертає відновлений запис."""
        ...


def require(repo: Repository, item_id: int) -> Item:
    """Повертає запис або піднімає KeyError, якщо його немає."""
    item = repo.get(item_id)
    if item is None:
        raise KeyError(f"запис #{item_id} не знайдено")
    return item


class AddItem:
    """Команда додавання нового запису."""

    name = "added"

    def __init__(self, repo: Repository, item: Item) -> None:
        """Зберігає отримувач сховища та початковий запис."""
        self._repo = repo
        self._item = item
        self._id = 0

    def execute(self) -> Item:
        """Додає запис і запам'ятовує призначений сховищем id."""
        stored = self._repo.add(self._item)
        if stored.id is None:
            raise ValueError("сховище не призначило запису id")
        self._id = stored.id
        return stored

    def undo(self) -> Item:
        """Видаляє саме той запис, який було додано цією командою."""
        stored = require(self._repo, self._id)
        self._repo.delete(self._id)
        return stored


class SetStatus:
    """Базова команда зміни статусу запису."""

    name = "status"

    def __init__(self, repo: Repository, item_id: int, status: Status) -> None:
        """Зберігає сховище, id та новий статус; старий статус ще не читає."""
        self._repo = repo
        self._item_id = item_id
        self._status = status
        self._previous = status

    def execute(self) -> Item:
        """Зберігає попередній статус під час виконання та записує новий."""
        item = require(self._repo, self._item_id)
        self._previous = item.status
        item.move_to(self._status)
        self._repo.update(item)
        return item

    def undo(self) -> Item:
        """Повертає статус, який був перед виконанням команди."""
        item = require(self._repo, self._item_id)
        item.move_to(self._previous)
        self._repo.update(item)
        return item


class CompleteItem(SetStatus):
    """Команда позначення запису виконаним."""

    name = "completed"

    def __init__(self, repo: Repository, item_id: int) -> None:
        """Створює команду встановлення статусу DONE."""
        super().__init__(repo, item_id, Status.DONE)


class CancelItem(SetStatus):
    """Команда скасування запису."""

    name = "cancelled"

    def __init__(self, repo: Repository, item_id: int) -> None:
        """Створює команду встановлення статусу CANCELLED."""
        super().__init__(repo, item_id, Status.CANCELLED)


class CommandHistory:
    """Обмежена історія виконаних і скасованих команд."""

    def __init__(self, size: int) -> None:
        """Створює дві черги історії з однаковою максимальною довжиною."""
        self._done: deque[Command] = deque(maxlen=size)
        self._undone: deque[Command] = deque(maxlen=size)

    def run(self, command: Command) -> Item:
        """Виконує команду, додає її в історію та очищає redo."""
        item = command.execute()
        self._done.append(command)
        self._undone.clear()
        return item

    def undo(self) -> Item | None:
        """Скасовує останню команду або повертає None для порожньої історії."""
        if not self._done:
            return None
        command = self._done.pop()
        item = command.undo()
        self._undone.append(command)
        return item

    def redo(self) -> Item | None:
        """Повторно виконує останню скасовану команду або повертає None."""
        if not self._undone:
            return None
        command = self._undone.pop()
        item = command.execute()
        self._done.append(command)
        return item


class ReopenItem(SetStatus):
    """Команда повернення запису до стану new."""

    name = "reopened"

    def __init__(self, repo: Repository, item_id: int) -> None:
        super().__init__(repo, item_id, Status.NEW)
