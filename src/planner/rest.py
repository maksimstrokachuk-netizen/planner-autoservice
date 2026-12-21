"""Клієнт REST API, який реалізує інтерфейс Repository."""

from http import HTTPStatus
from typing import Final, cast

import requests

from planner import __version__
from planner.models import Item, ItemDict, Status

USER_AGENT: Final = f"planner/{__version__}"


class RestRepository:
    """Репозиторій, що працює із сервером через HTTP та JSON."""

    def __init__(self, base_url: str, timeout: float = 5.0) -> None:
        """Створює HTTP-сесію з типовими заголовками й тайм-аутом."""
        self._base = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            }
        )

    def close(self) -> None:
        """Закриває HTTP-сесію."""
        self._session.close()

    def _url(self, item_id: int | None = None) -> str:
        """Формує адресу колекції або окремого запису."""
        if item_id is None:
            return f"{self._base}/items"
        return f"{self._base}/items/{item_id}"

    def _fetch(self, params: dict[str, str]) -> list[Item]:
        """Отримує список записів і перевіряє код HTTP-відповіді."""
        response = self._session.get(
            self._url(), params=params, timeout=self._timeout
        )
        response.raise_for_status()
        records = cast(list[ItemDict], response.json())
        return [Item.from_dict(record) for record in records]

    def add(self, item: Item) -> Item:
        """Створює запис POST-запитом і повертає серверний id."""
        response = self._session.post(
            self._url(), json=item.to_dict(), timeout=self._timeout
        )
        response.raise_for_status()
        return Item.from_dict(cast(ItemDict, response.json()))

    def get(self, item_id: int) -> Item | None:
        """Отримує запис; для відповіді 404 повертає None."""
        response = self._session.get(self._url(item_id), timeout=self._timeout)
        if response.status_code == HTTPStatus.NOT_FOUND:
            return None
        response.raise_for_status()
        return Item.from_dict(cast(ItemDict, response.json()))

    def update(self, item: Item) -> None:
        """Повністю оновлює запис методом PUT."""
        if item.id is None:
            raise KeyError("запис без id не знайдено")
        response = self._session.put(
            self._url(item.id), json=item.to_dict(), timeout=self._timeout
        )
        if response.status_code == HTTPStatus.NOT_FOUND:
            raise KeyError(f"запис #{item.id} не знайдено")
        response.raise_for_status()

    def delete(self, item_id: int) -> bool:
        """Видаляє запис; повертає False, якщо сервер відповів 404."""
        response = self._session.delete(
            self._url(item_id), timeout=self._timeout
        )
        if response.status_code == HTTPStatus.NOT_FOUND:
            return False
        response.raise_for_status()
        return True

    def filter(self, status: Status) -> list[Item]:
        """Отримує записи одного статусу через параметр запиту."""
        return self._fetch({"status": status.value})

    def list(self) -> list[Item]:
        """Отримує всі записи з колекції."""
        return self._fetch({})
