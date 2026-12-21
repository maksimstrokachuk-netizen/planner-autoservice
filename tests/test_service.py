"""Тести сервісу, подій та історії команд."""

import pytest
from planner.models import Item
from tests.variant import RAW_ITEMS, HISTORY_SIZE

def test_add_and_undo(service,counter) -> None:
    item=service.add(Item.from_line(RAW_ITEMS[0])); assert item.id==1 and counter.counts["added"]==1
    assert service.undo() and service.items(lambda xs: xs)==[]
def test_redo(service) -> None:
    service.add(Item.from_line(RAW_ITEMS[0])); service.undo(); assert service.redo()
def test_new_action_clears_redo(service) -> None:
    service.add(Item.from_line(RAW_ITEMS[0])); service.undo(); service.add(Item.from_line(RAW_ITEMS[1])); assert not service.redo()
def test_history_empty(service) -> None: assert not service.undo() and not service.redo()
def test_export(service) -> None:
    service.add(Item.from_line(RAW_ITEMS[0])); assert service.export("csv",lambda xs:xs)
@pytest.mark.parametrize("n", range(1,6))
def test_multiple_adds(service,n: int) -> None:
    for i in range(n): service.add(Item.from_line(RAW_ITEMS[i]))
    assert len(service.items(lambda xs:xs))==n
def test_complete(service) -> None:
    item=service.add(Item.from_line(RAW_ITEMS[0])); assert service.complete(item.id).status.value=="done"
def test_cancel(service) -> None:
    item=service.add(Item.from_line(RAW_ITEMS[0])); assert service.cancel(item.id).status.value=="cancelled"
