"""Декоратори сховища: журналювання та кешування."""

import copy

from planner.models import Item
from planner.storage import Repository


class LoggingRepository:
    """Декоратор Repository, який записує виклики методів у журнал."""

    def __init__(self, inner: Repository, log: list[str]) -> None:
        """Зберігає внутрішнє сховище та спільний список журналу."""
        self._inner = inner
        self.log = log

    def add(self, item: Item) -> Item:
        """Додає запис і фіксує призначений сховищем ідентифікатор."""
        stored = self._inner.add(item)
        self.log.append(f"add #{stored.id}")
        return stored

    def get(self, item_id: int) -> Item | None:
        """Журналює читання перед делегуванням."""
        self.log.append(f"get #{item_id}")
        return self._inner.get(item_id)

    def update(self, item: Item) -> None:
        """Журналює оновлення перед делегуванням."""
        self.log.append(f"update #{item.id}")
        self._inner.update(item)

    def delete(self, item_id: int) -> bool:
        """Журналює видалення перед делегуванням."""
        self.log.append(f"delete #{item_id}")
        return self._inner.delete(item_id)

    def list(self) -> list[Item]:
        """Журналює отримання всіх записів і делегує виклик."""
        self.log.append("list")
        return self._inner.list()


class CachingRepository:
    """Декоратор Repository з кешем списку записів."""

    def __init__(self, inner: Repository) -> None:
        """Зберігає внутрішнє сховище та ініціалізує лічильники кешу."""
        self._inner = inner
        self._cache: list[Item] | None = None
        self.hits = 0
        self.misses = 0

    def add(self, item: Item) -> Item:
        """Додає запис і скидає кеш."""
        self._cache = None
        return self._inner.add(item)

    def get(self, item_id: int) -> Item | None:
        """Делегує отримання одного запису без кешування."""
        return self._inner.get(item_id)

    def update(self, item: Item) -> None:
        """Оновлює запис і скидає кеш."""
        self._cache = None
        self._inner.update(item)

    def delete(self, item_id: int) -> bool:
        """Видаляє запис і скидає кеш."""
        self._cache = None
        return self._inner.delete(item_id)

    def list(self) -> list[Item]:
        """Повертає глибоку копію кешу або завантажує його зі сховища."""
        if self._cache is None:
            self.misses += 1
            self._cache = self._inner.list()
        else:
            self.hits += 1
        return copy.deepcopy(self._cache)
