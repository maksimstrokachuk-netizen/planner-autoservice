"""Перенесення записів між сховищами та порівняння їхнього вмісту."""

from planner.storage import Repository

type Row = tuple[str, str, float, str, str, tuple[str, ...]]


def copy_items(source: Repository, target: Repository) -> dict[int, int]:
    """Копіює всі записи й повертає відповідність старих і нових id."""
    mapping: dict[int, int] = {}
    for item in source.list():
        old_id = item.id
        stored = target.add(item)
        if old_id is None or stored.id is None:
            raise ValueError("сховище не призначило запису id")
        mapping[old_id] = stored.id
    return mapping


def snapshot(repo: Repository) -> list[Row]:
    """Створює відсортований знімок без id для порівняння сховищ."""
    return sorted(
        (
            item.title,
            item.category,
            item.amount,
            item.day.isoformat(),
            item.status.value,
            tuple(sorted(item.tags)),
        )
        for item in repo.list()
    )
