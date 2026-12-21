"""Фасад сервісного шару планувальника."""

from planner.adapters import ItemSource
from planner.commands import (
    AddItem,
    CancelItem,
    Command,
    CommandHistory,
    CompleteItem,
    ReopenItem,
)
from planner.events import EventBus
from planner.exporters import create_exporter
from planner.models import Item
from planner.sorting import Sorter
from planner.storage import Repository


class PlannerService:
    """Єдиний високорівневий інтерфейс до сховища, команд і подій."""

    def __init__(
        self, repo: Repository, bus: EventBus, history_size: int
    ) -> None:
        """Зберігає залежності та створює історію команд."""
        self._repo = repo
        self._bus = bus
        self._history = CommandHistory(history_size)

    def _run(self, command: Command) -> Item:
        """Виконує команду та публікує відповідну подію після успіху."""
        item = self._history.run(command)
        self._bus.publish(command.name, item)
        return item

    def add(self, item: Item) -> Item:
        """Додає запис через команду та сповіщає підписників."""
        return self._run(AddItem(self._repo, item))

    def complete(self, item_id: int) -> Item:
        """Позначає запис виконаним."""
        return self._run(CompleteItem(self._repo, item_id))

    def cancel(self, item_id: int) -> Item:
        """Позначає запис скасованим."""
        return self._run(CancelItem(self._repo, item_id))

    def reopen(self, item_id: int) -> Item:
        """Повертає виконаний або скасований запис у стан new."""
        return self._run(ReopenItem(self._repo, item_id))

    def import_from(self, source: ItemSource) -> int:
        """Імпортує всі записи з джерела через сервісний метод add."""
        items = source.fetch()
        for item in items:
            self.add(item)
        return len(items)

    def undo(self) -> bool:
        """Скасовує останню команду та публікує подію undone."""
        item = self._history.undo()
        if item is None:
            return False
        self._bus.publish("undone", item)
        return True

    def redo(self) -> bool:
        """Повторює останню скасовану команду та публікує подію redone."""
        item = self._history.redo()
        if item is None:
            return False
        self._bus.publish("redone", item)
        return True

    def items(self, sorter: Sorter) -> list[Item]:
        """Повертає записи сховища, впорядковані переданою стратегією."""
        return sorter(self._repo.list())

    def export(self, fmt: str, sorter: Sorter) -> str:
        """Експортує записи у заданому форматі після сортування."""
        return create_exporter(fmt).export(self.items(sorter))
