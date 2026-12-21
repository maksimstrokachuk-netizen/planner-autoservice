"""Статистика записів та узагальнена історія останніх дій."""

from collections import Counter, defaultdict, deque
from collections.abc import Iterable, Sequence

from planner.models import Item, Status, Summary


def count_by_status(items: Iterable[Item]) -> Counter[Status]:
    """Підраховує кількість записів кожного статусу."""
    counts: Counter[Status] = Counter()
    for item in items:
        counts[item.status] += 1
    return counts


def group_by_category(items: Iterable[Item]) -> defaultdict[str, list[Item]]:
    """Групує записи за категоріями, зберігаючи порядок надходження."""
    groups: defaultdict[str, list[Item]] = defaultdict(list)
    for item in items:
        groups[item.category].append(item)
    return groups


def top_categories(items: Iterable[Item], n: int) -> list[tuple[str, int]]:
    """Повертає n найчастіших категорій."""
    counts: Counter[str] = Counter(item.category for item in items)
    return counts.most_common(n)


def summarize(items: Sequence[Item]) -> Summary:
    """Обчислює кількість, загальну та середню суму записів."""
    quantity = len(items)
    total = round(sum(item.amount for item in items), 2)
    average = round(total / quantity, 2) if quantity else 0.0
    return Summary(quantity, total, average)


class History[T]:
    """Обмежена історія дій із можливістю скасувати останню дію."""

    def __init__(self, size: int) -> None:
        self._actions: deque[T] = deque(maxlen=size)

    def add(self, action: T) -> None:
        """Додає дію в кінець історії."""
        self._actions.append(action)

    def undo(self) -> T | None:
        """Видаляє та повертає останню дію або None для порожньої історії."""
        if not self._actions:
            return None
        return self._actions.pop()

    def recent(self) -> list[T]:
        """Повертає дії від найстарішої до найновішої."""
        return list(self._actions)

    def __len__(self) -> int:
        return len(self._actions)
