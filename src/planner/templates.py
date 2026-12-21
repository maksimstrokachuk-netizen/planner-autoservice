"""Реєстр шаблонів записів та створення їхніх незалежних копій."""

import copy
from dataclasses import replace
from typing import Any

from planner.models import Item


class TemplateRegistry:
    """Зберігає зразки Item і створює нові записи на їхній основі."""

    def __init__(self) -> None:
        self._templates: dict[str, Item] = {}

    def register(self, name: str, template: Item) -> None:
        """Реєструє шаблон під заданим ім'ям."""
        self._templates[name] = template

    def create(self, name: str, **changes: Any) -> Item:
        """Створює глибоку копію шаблону із заданими змінами."""
        if name not in self._templates:
            raise ValueError(f"невідомий шаблон: {name!r}") from None
        return replace(copy.deepcopy(self._templates[name]), **changes)

    def names(self) -> list[str]:
        """Повертає зареєстровані назви за абеткою."""
        return sorted(self._templates)
