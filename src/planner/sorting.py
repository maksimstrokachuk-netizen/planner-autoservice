"""Стратегії впорядкування записів автосервісу."""

from collections.abc import Callable
from datetime import date

from planner.models import Item, Status

type Sorter = Callable[[list[Item]], list[Item]]


def by_day(items: list[Item]) -> list[Item]:
    """Сортує записи за датою, а потім за назвою."""
    return sorted(items, key=lambda item: (item.day, item.title))


def by_amount(items: list[Item]) -> list[Item]:
    """Сортує записи за сумою за спаданням, а потім за назвою."""
    return sorted(items, key=lambda item: (-item.amount, item.title))


def by_title(items: list[Item]) -> list[Item]:
    """Сортує записи за назвою."""
    return sorted(items, key=lambda item: item.title)


class UrgencySorter:
    """Стратегія зі станом: нові та близькі за датою записи мають пріоритет."""

    def __init__(self, today: date) -> None:
        """Зберігає контрольну дату для оцінювання терміновості."""
        self.today = today

    def __call__(self, items: list[Item]) -> list[Item]:
        """Повертає записи за терміновістю."""
        return sorted(items, key=self._key)

    def _key(self, item: Item) -> tuple[bool, int, str]:
        """Формує ключ: нові статуси, відстань до дати, назва."""
        return (
            item.status is not Status.NEW,
            abs((item.day - self.today).days),
            item.title,
        )


SORTERS: dict[str, Sorter] = {
    "day": by_day,
    "amount": by_amount,
    "title": by_title,
}


def get_sorter(name: str, today: date) -> Sorter:
    """Повертає стратегію за назвою, створюючи UrgencySorter окремо."""
    if name == "urgency":
        return UrgencySorter(today)
    try:
        return SORTERS[name]
    except KeyError:
        raise ValueError(f"невідома стратегія: {name!r}") from None
