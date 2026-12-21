"""Тести запитів, статистики, сортування та експорту."""

import pytest
from planner.query import ItemQueryBuilder
from planner.sorting import SORTERS, get_sorter
from planner.stats import summarize, count_by_status, top_categories
from planner.exporters import create_exporter
from planner.models import Item
from planner.config import FORMATS
from tests.variant import RAW_ITEMS, TOTAL, BY_STATUS

def test_query_builder_filters_minimum(items) -> None:
    result=ItemQueryBuilder().min_amount(3000).build().apply(items); assert all(x.amount>=3000 for x in result)
@pytest.mark.parametrize("key", list(SORTERS), ids=list(SORTERS))
def test_sorters_are_permutations(items,key: str) -> None:
    result=get_sorter(key)(items); assert sorted(x.id or 0 for x in result)==sorted(x.id or 0 for x in items)
def test_summary_total(items) -> None: assert summarize(items).total == pytest.approx(TOTAL)
def test_empty_summary() -> None: assert summarize([]).quantity == 0
def test_status_counts(items) -> None:
    got=count_by_status(items); assert got[next(s for s in got if s.value=="new")] == BY_STATUS["new"]
def test_top_categories(items) -> None: assert top_categories(items)
@pytest.mark.parametrize("fmt", FORMATS, ids=FORMATS)
def test_export_formats(items,fmt: str) -> None: assert create_exporter(fmt).export(items)
def test_unknown_export_rejected(items) -> None:
    with pytest.raises(ValueError): create_exporter("xml")
@pytest.mark.parametrize("amount", [1,10,100,999,1000,1001,2500,5000])
def test_minimum_query(amount: float) -> None:
    q=ItemQueryBuilder().min_amount(amount).build(); assert q.minimum==amount
