"""Тести запитів, статистики, сортування та експорту."""

import pytest

from planner.config import FORMATS
from planner.exporters import create_exporter
from planner.models import Item
from planner.query import ItemQueryBuilder
from planner.sorting import SORTERS, get_sorter
from planner.stats import count_by_status, summarize, top_categories
from tests.variant import BY_STATUS, TOTAL


def test_query_builder_filters_minimum(items: list[Item]) -> None:
    result = ItemQueryBuilder().min_amount(3000).build().apply(items)
    assert all(x.amount >= 3000 for x in result)


@pytest.mark.parametrize("key", list(SORTERS), ids=list(SORTERS))
def test_sorters_are_permutations(items: list[Item], key: str) -> None:
    from tests.variant import TODAY

    result = get_sorter(key, TODAY)(items)
    assert sorted(x.id or 0 for x in result) == sorted(
        x.id or 0 for x in items
    )


def test_summary_total(items: list[Item]) -> None:
    assert summarize(items).total == pytest.approx(TOTAL)


def test_empty_summary() -> None:
    assert summarize([]).quantity == 0


def test_status_counts(items: list[Item]) -> None:
    got = count_by_status(items)
    assert got[next(s for s in got if s.value == "new")] == BY_STATUS["new"]


def test_top_categories(items: list[Item]) -> None:
    assert top_categories(items, 3)


@pytest.mark.parametrize("fmt", FORMATS, ids=FORMATS)
def test_export_formats(items: list[Item], fmt: str) -> None:
    assert create_exporter(fmt).export(items)


def test_unknown_export_rejected(items: list[Item]) -> None:
    with pytest.raises(ValueError):
        create_exporter("xml")


@pytest.mark.parametrize("amount", [1, 10, 100, 999, 1000, 1001, 2500, 5000])
def test_minimum_query(amount: float) -> None:
    q = ItemQueryBuilder().min_amount(amount).build()
    assert q.min_amount == amount


def test_builder_all_options(items: list[Item]) -> None:
    from planner.models import Status

    q = (
        ItemQueryBuilder()
        .with_status(Status.NEW)
        .in_category("діагностика")
        .min_amount(1000)
        .order_by("amount", descending=True)
        .limit(2)
        .build()
    )
    result = q.apply(items)
    assert len(result) <= 2 and all(x.status is Status.NEW for x in result)


def test_builder_invalid_limit() -> None:
    with pytest.raises(ValueError, match="додатним"):
        ItemQueryBuilder().limit(0).build()


def test_builder_invalid_order() -> None:
    with pytest.raises(ValueError, match="недопустиме поле"):
        ItemQueryBuilder().order_by("unknown")


def test_unknown_sorter(items: list[Item]) -> None:
    from datetime import date

    with pytest.raises(ValueError, match="невідома стратегія"):
        get_sorter("unknown", date.today())


def test_urgency_sorter(items: list[Item]) -> None:
    from datetime import date

    assert len(get_sorter("urgency", date(2026, 10, 15))(items)) == len(items)
