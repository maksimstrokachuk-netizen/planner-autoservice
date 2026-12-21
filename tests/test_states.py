"""Тести автомата станів запису."""

import pytest

from planner.events import EVENTS, EventBus, EventCounter
from planner.models import TRANSITIONS, Item, Status, TransitionError
from planner.service import PlannerService
from planner.storage import MemoryRepository
from tests.variant import RAW_ITEMS

VALID = [
    (Status.NEW, Status.DONE),
    (Status.NEW, Status.CANCELLED),
    (Status.DONE, Status.NEW),
    (Status.CANCELLED, Status.NEW),
]


@pytest.mark.parametrize(
    "old,new",
    VALID,
    ids=["new-done", "new-cancelled", "done-new", "cancelled-new"],
)
def test_allowed_transitions(old: Status, new: Status) -> None:
    x = Item.from_line(RAW_ITEMS[0])
    x.status = old
    x.move_to(new)
    assert x.status is new


@pytest.mark.parametrize(
    "old,new",
    [
        (Status.NEW, Status.NEW),
        (Status.DONE, Status.DONE),
        (Status.DONE, Status.CANCELLED),
        (Status.CANCELLED, Status.CANCELLED),
        (Status.CANCELLED, Status.DONE),
    ],
    ids=[
        "new-new",
        "done-done",
        "done-cancel",
        "cancel-cancel",
        "cancel-done",
    ],
)
def test_forbidden_transitions(old: Status, new: Status) -> None:
    x = Item.from_line(RAW_ITEMS[0])
    x.status = old
    with pytest.raises(TransitionError, match="заборонено"):
        x.move_to(new)
    assert x.status is old


def test_transition_table_matches_diagram() -> None:
    assert TRANSITIONS[Status.NEW] == frozenset(
        {Status.DONE, Status.CANCELLED}
    )
    assert TRANSITIONS[Status.DONE] == frozenset({Status.NEW})
    assert TRANSITIONS[Status.CANCELLED] == frozenset({Status.NEW})


def test_service_sequence() -> None:
    counter = EventCounter()
    bus = EventBus()
    for event in EVENTS:
        bus.subscribe(event, counter)
    service = PlannerService(MemoryRepository(), bus, 4)
    x = service.add(Item.from_line(RAW_ITEMS[0]))
    assert x.id is not None
    service.complete(x.id)
    with pytest.raises(TransitionError):
        service.cancel(x.id)
    service.reopen(x.id)
    service.cancel(x.id)
    assert counter.counts["reopened"] == 1


def test_undo_redo_transition() -> None:
    s = PlannerService(MemoryRepository(), EventBus(), 4)
    x = s.add(Item.from_line(RAW_ITEMS[0]))
    assert x.id is not None
    s.complete(x.id)
    assert s.undo()
    assert s.redo()


@pytest.mark.parametrize("status", list(Status), ids=lambda s: s.value)
def test_all_status_values(status: Status) -> None:
    assert Status(status.value) is status
