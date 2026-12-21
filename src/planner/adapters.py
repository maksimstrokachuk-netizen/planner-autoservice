"""Адаптер зовнішнього трекера до моделі записів планувальника."""

from collections.abc import Sequence
from datetime import date
from typing import Final, Protocol, TypedDict

from planner.models import Item, Status


class ForeignRecord(TypedDict):
    """Запис у форматі зовнішнього трекера."""

    name: str
    group: str
    qty: str
    state: int
    due: str
    labels: str


class ItemSource(Protocol):
    """Цільовий інтерфейс джерела записів планувальника."""

    def fetch(self) -> list[Item]:
        """Повертає записи у внутрішньому форматі."""
        ...


class ForeignTrackerClient:
    """Імітація сторонньої бібліотеки, інтерфейс якої не змінюємо."""

    def __init__(self, records: Sequence[ForeignRecord]) -> None:
        """Зберігає копію послідовності зовнішніх записів."""
        self._records = list(records)

    def get_records(self) -> list[ForeignRecord]:
        """Повертає копію записів трекера."""
        return list(self._records)


STATES: Final[dict[int, Status]] = {
    0: Status.NEW,
    1: Status.DONE,
    2: Status.CANCELLED,
}


class TrackerAdapter:
    """Перетворює дані зовнішнього трекера на об'єкти Item."""

    def __init__(self, client: ForeignTrackerClient) -> None:
        """Отримує адаптований об'єкт через композицію."""
        self._client = client

    def fetch(self) -> list[Item]:
        """Завантажує та перетворює всі записи зовнішнього трекера."""
        return [self._convert(record) for record in self._client.get_records()]

    @staticmethod
    def _convert(record: ForeignRecord) -> Item:
        """Перетворює один зовнішній запис на Item."""
        state = record["state"]
        if state not in STATES:
            raise ValueError(f"невідомий стан трекера: {state!r}")
        day, month, year = (int(part) for part in record["due"].split("."))
        return Item(
            title=record["name"],
            category=record["group"],
            amount=float(record["qty"].replace(",", ".")),
            day=date(year, month, day),
            status=STATES[state],
            tags={
                tag.strip()
                for tag in record["labels"].split("|")
                if tag.strip()
            },
        )
