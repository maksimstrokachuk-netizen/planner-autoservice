"""Шина подій та підписники для сповіщення про зміни планувальника."""

from collections import Counter, defaultdict
from collections.abc import Callable
from typing import Final

from planner.models import Item

type Handler = Callable[[str, Item], None]
EVENTS: Final[tuple[str, ...]] = (
    "added",
    "completed",
    "cancelled",
    "reopened",
    "undone",
    "redone",
)


class EventBus:
    """Публікує події всім зареєстрованим підписникам."""

    def __init__(self) -> None:
        """Створює словник списків обробників за типами подій."""
        self._subscribers: defaultdict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event: str, handler: Handler) -> None:
        """Додає обробник у кінець списку підписників."""
        self._subscribers[event].append(handler)

    def unsubscribe(self, event: str, handler: Handler) -> None:
        """Видаляє обробник; якщо його немає, виникає ValueError."""
        self._subscribers[event].remove(handler)

    def publish(self, event: str, item: Item) -> int:
        """Викликає копію списку обробників і повертає їхню кількість."""
        handlers = list(self._subscribers[event])
        for handler in handlers:
            handler(event, item)
        return len(handlers)


class AuditLog:
    """Підписник, який записує події у текстовий журнал."""

    def __init__(self) -> None:
        """Створює порожній журнал."""
        self.lines: list[str] = []

    def __call__(self, event: str, item: Item) -> None:
        """Додає до журналу назву події, id та назву запису."""
        self.lines.append(f"{event}: #{item.id} {item.title}")


class EventCounter:
    """Підписник, який рахує кількість подій кожного виду."""

    def __init__(self) -> None:
        """Створює лічильник подій."""
        self.counts: Counter[str] = Counter()

    def __call__(self, event: str, item: Item) -> None:
        """Збільшує лічильник для отриманого типу події."""
        self.counts[event] += 1
