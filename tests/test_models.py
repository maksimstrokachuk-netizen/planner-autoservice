"""Тести моделі запису автосервісу."""

from datetime import timedelta

import pytest

from planner.models import Item, Status
from tests.variant import RAW_ITEMS, TODAY


@pytest.mark.parametrize(
    "line", RAW_ITEMS, ids=[f"record-{i}" for i in range(1, 9)]
)
def test_parse_roundtrip(line: str) -> None:
    item = Item.from_line(line)
    assert Item.from_dict(item.to_dict()) == item


@pytest.mark.parametrize(
    "line,match",
    [
        ("a;b", "6 полів"),
        ("2026-99-99;x;y;1;new;", "month"),
        ("2026-10-15;x;y;abc;new;", "could not convert"),
        ("2026-10-15;x;y;0;new;", "додатною"),
        ("2026-10-15;x;y;1;unknown;", "unknown"),
        ("2026-10-15;x;;1;new;", "порожньою"),
    ],
)
def test_invalid_lines(line: str, match: str) -> None:
    with pytest.raises((ValueError, TypeError), match=match):
        Item.from_line(line)


def test_tags_are_trimmed() -> None:
    x = Item.from_line("2026-10-15;x;Назва;10;new; a, b ,,a")
    assert x.tags == {"a", "b"}


@pytest.mark.parametrize(
    "delta,expected", [(-1, True), (0, False), (1, False)]
)
def test_overdue_boundaries(delta: int, expected: bool) -> None:
    x = Item.from_line(RAW_ITEMS[0])
    x.day = TODAY + timedelta(days=delta)
    assert x.is_overdue(TODAY) is expected


@pytest.mark.parametrize("status", [Status.DONE, Status.CANCELLED])
def test_closed_items_not_overdue(status: Status) -> None:
    x = Item.from_line(RAW_ITEMS[0])
    x.status = status
    x.day = TODAY - timedelta(days=1)
    assert not x.is_overdue(TODAY)


@pytest.mark.parametrize("amount", [0, -1, -0.01])
def test_nonpositive_amount_rejected(amount: float) -> None:
    from datetime import date

    with pytest.raises(ValueError, match="додатною"):
        Item("x", "c", amount, date.today())
