"""Незмінний запит та будівельник запитів до записів."""

from collections.abc import Iterable
from dataclasses import dataclass
from operator import attrgetter
from typing import Final, Self

from planner.models import Item, Status

ORDER_FIELDS: Final = ("day", "amount", "title")


@dataclass(frozen=True)
class ItemQuery:
    """Набір умов фільтрації та сортування записів."""

    status: Status | None = None
    category: str | None = None
    min_amount: float = 0
    order_by: str = "day"
    descending: bool = False
    limit: int | None = None

    def apply(self, items: Iterable[Item]) -> list[Item]:
        """Фільтрує, сортує та за потреби обмежує список записів."""
        result = [
            item
            for item in items
            if (self.status is None or item.status is self.status)
            and (self.category is None or item.category == self.category)
            and item.amount >= self.min_amount
        ]
        result.sort(key=attrgetter(self.order_by), reverse=self.descending)
        return result[: self.limit] if self.limit is not None else result


class ItemQueryBuilder:
    """Поступово налаштовує та створює незмінний ItemQuery."""

    def __init__(self) -> None:
        self._status: Status | None = None
        self._category: str | None = None
        self._min_amount = 0.0
        self._order_by = "day"
        self._descending = False
        self._limit: int | None = None

    def with_status(self, status: Status) -> Self:
        self._status = status
        return self

    def in_category(self, category: str) -> Self:
        self._category = category
        return self

    def min_amount(self, amount: float) -> Self:
        self._min_amount = amount
        return self

    def limit(self, n: int) -> Self:
        self._limit = n
        return self

    def order_by(self, field: str, *, descending: bool = False) -> Self:
        if field not in ORDER_FIELDS:
            raise ValueError(f"недопустиме поле сортування: {field!r}")
        self._order_by = field
        self._descending = descending
        return self

    def build(self) -> ItemQuery:
        if self._limit is not None and self._limit <= 0:
            raise ValueError(f"limit має бути додатним: {self._limit}")
        return ItemQuery(
            status=self._status,
            category=self._category,
            min_amount=self._min_amount,
            order_by=self._order_by,
            descending=self._descending,
            limit=self._limit,
        )
