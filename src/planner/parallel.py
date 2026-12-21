"""Паралельний експорт потоками та обчислення процесами."""

import threading
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from planner.exporters import create_exporter
from planner.models import Item
from planner.stats import group_by_category


def export_file(items: list[Item], fmt: str, folder: Path) -> tuple[str, int]:
    """Створює один файл експорту та повертає ім'я й кількість байтів."""
    data = create_exporter(fmt).export(items).encode("utf-8")
    path = folder / f"items.{fmt}"
    path.write_bytes(data)
    return path.name, len(data)


def export_all(
    items: list[Item], formats: tuple[str, ...], folder: Path
) -> list[tuple[str, int]]:
    """Паралельно експортує записи у всі формати пулом потоків."""
    folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=len(formats)) as pool:
        futures = [
            pool.submit(export_file, items, fmt, folder) for fmt in formats
        ]
        return [future.result() for future in futures]


class SafeCounter:
    """Потокобезпечний лічильник зі спільним блокуванням."""

    def __init__(self) -> None:
        """Ініціалізує нульове значення та Lock."""
        self._value = 0
        self._lock = threading.Lock()

    def increment(self) -> None:
        """Атомарно збільшує значення лічильника."""
        with self._lock:
            self._value += 1

    @property
    def value(self) -> int:
        """Повертає значення під блокуванням."""
        with self._lock:
            return self._value


def count_in_threads(counter: SafeCounter, threads: int, times: int) -> int:
    """Запускає кілька потоків, які збільшують один
    потокобезпечний лічильник."""

    def worker() -> None:
        for _ in range(times):
            counter.increment()

    workers = [threading.Thread(target=worker) for _ in range(threads)]
    for thread in workers:
        thread.start()
    for thread in workers:
        thread.join()
    return counter.value


def category_total(group: tuple[str, list[float]]) -> tuple[str, float]:
    """Обчислює суму однієї категорії; функція верхнього рівня для pickle."""
    category, amounts = group
    return category, round(sum(amounts), 2)


def totals_by_category(items: list[Item], workers: int) -> dict[str, float]:
    """Паралельно обчислює суми за категоріями пулом процесів."""
    grouped = group_by_category(items)
    groups = [
        (category, [item.amount for item in records])
        for category, records in grouped.items()
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return dict(pool.map(category_total, groups))
