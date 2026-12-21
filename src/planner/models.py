"""Модель запису предметної області та типи даних планувальника."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from typing import Final, NamedTuple, Self, TypedDict


class Status(StrEnum):
    """Можливі стани запису автосервісу."""

    NEW = "new"
    DONE = "done"
    CANCELLED = "cancelled"


class TransitionError(ValueError):
    """Заборонений перехід між станами запису."""


TRANSITIONS: Final[Mapping[Status, frozenset[Status]]] = {
    Status.NEW: frozenset({Status.DONE, Status.CANCELLED}),
    Status.DONE: frozenset({Status.NEW}),
    Status.CANCELLED: frozenset({Status.NEW}),
}


class ItemDict(TypedDict):
    """Словникове подання запису для серіалізації."""

    id: int | None
    title: str
    category: str
    amount: float
    day: str
    status: str
    tags: list[str]


@dataclass
class Item:
    """Запис роботи автосервісу на певну дату."""

    title: str
    category: str
    amount: float
    day: date
    status: Status = Status.NEW
    tags: set[str] = field(default_factory=set)
    id: int | None = None

    def __post_init__(self) -> None:
        """Очищає назву та перевіряє обов'язкові значення."""
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("назва запису не може бути порожньою")
        if self.amount <= 0:
            raise ValueError(f"сума має бути додатною: {self.amount!r}")

    def move_to(self, status: Status) -> None:
        """Змінює стан лише відповідно до таблиці переходів."""
        if status not in TRANSITIONS[self.status]:
            raise TransitionError(
                f"запис №{self.id}: перехід {self.status} → "
                f"{status} заборонено"
            )
        self.status = status

    def is_overdue(self, today: date) -> bool:
        """Повертає True для невиконаного запису з минулою датою."""
        return self.status is Status.NEW and self.day < today

    def to_dict(self) -> ItemDict:
        """Перетворює запис на словник із сімома полями."""
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "amount": self.amount,
            "day": self.day.isoformat(),
            "status": self.status.value,
            "tags": sorted(self.tags),
        }

    @classmethod
    def from_dict(cls, data: ItemDict) -> Self:
        """Створює запис зі словникового подання."""
        return cls(
            title=data["title"],
            category=data["category"],
            amount=data["amount"],
            day=date.fromisoformat(data["day"]),
            status=Status(data["status"]),
            tags=set(data["tags"]),
            id=data["id"],
        )

    @classmethod
    def from_line(cls, line: str) -> Self:
        """Створює запис із рядка «дата;категорія;назва;сума;статус;теги»."""
        parts = line.split(";")
        if len(parts) != 6:
            raise ValueError(f"очікується 6 полів через «;»: {line!r}")
        day_text, category, title, amount_text, status_text, tags_text = parts
        tags = {tag.strip() for tag in tags_text.split(",") if tag.strip()}
        return cls(
            title=title,
            category=category,
            amount=float(amount_text),
            day=date.fromisoformat(day_text),
            status=Status(status_text),
            tags=tags,
        )


class Summary(NamedTuple):
    """Кількість, загальна сума та середнє значення записів."""

    quantity: int
    total: float
    average: float
