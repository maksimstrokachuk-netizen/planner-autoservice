"""Експортери записів та фабричний метод вибору формату."""

import json
from collections.abc import Callable, Iterable
from typing import Protocol

from planner.models import Item


class Exporter(Protocol):
    """Інтерфейс експортера записів."""

    def export(self, items: Iterable[Item]) -> str:
        """Повертає текстове подання записів."""
        ...


class CsvExporter:
    """Експортує записи у форматі CSV із роздільником крапка з комою."""

    def export(self, items: Iterable[Item]) -> str:
        rows = ["day;category;title;amount;status"]
        rows.extend(
            f"{item.day};{item.category};{item.title};{item.amount:g};{item.status}"
            for item in items
        )
        return "\n".join(rows)


class JsonExporter:
    """Експортує записи у форматі JSON."""

    def export(self, items: Iterable[Item]) -> str:
        return json.dumps(
            [item.to_dict() for item in items],
            ensure_ascii=False,
            indent=2,
        )


class MarkdownExporter:
    """Експортує записи у Markdown-таблицю."""

    def export(self, items: Iterable[Item]) -> str:
        rows = [
            "| Дата | Категорія | Назва | Сума | Статус |",
            "|---|---|---|---:|---|",
        ]
        rows.extend(
            f"| {item.day} | {item.category} | {item.title} | "
            f"{item.amount:g} | {item.status} |"
            for item in items
        )
        return "\n".join(rows)


EXPORTERS: dict[str, Callable[[], Exporter]] = {
    "csv": CsvExporter,
    "json": JsonExporter,
    "md": MarkdownExporter,
}


def create_exporter(fmt: str) -> Exporter:
    """Створює експортер за назвою формату."""
    try:
        return EXPORTERS[fmt]()
    except KeyError:
        raise ValueError(f"невідомий формат: {fmt!r}") from None
