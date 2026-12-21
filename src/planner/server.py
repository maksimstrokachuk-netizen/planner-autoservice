"""Навчальний REST-сервер планувальника (ГОТОВИЙ модуль: переписати без змін).

Сервер працює у фоновому потоці й зберігає записи в будь-якому Repository.
Ресурси: колекція /v1/items і окремий запис /v1/items/{id}.
"""

import json
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.parse import parse_qs, urlsplit

from planner.models import Item
from planner.storage import Repository

PREFIX = "/v1/items"


class PlannerApi(HTTPServer):
    """HTTP-сервер зі сховищем, журналом запитів і штучною затримкою."""

    def __init__(self, repo: Repository) -> None:
        """Порт 0: вільний порт обирає операційна система."""
        super().__init__(("127.0.0.1", 0), PlannerHandler)
        self.repo = repo
        self.log: list[str] = []
        self.delay = 0.0

    @property
    def base_url(self) -> str:
        """Адреса API, наприклад http://127.0.0.1:54321/v1."""
        return f"http://127.0.0.1:{self.server_port}/v1"

    def stop(self) -> None:
        """Зупиняє цикл обробки запитів і закриває сокет."""
        self.shutdown()
        self.server_close()

    def handle_error(self, request: Any, client_address: Any) -> None:
        """Обрив з'єднання клієнтом (тайм-аут) не друкуємо, решту — так."""
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)


class PlannerHandler(BaseHTTPRequestHandler):
    """Обробник одного запиту: метод do_<МЕТОД> для кожного методу HTTP."""

    server: PlannerApi

    def _send(
        self, status: HTTPStatus, body: object = None, location: str = ""
    ) -> None:
        """Відповідь: рядок стану, заголовки, порожній рядок, тіло JSON."""
        data = b""
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        if body is not None:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        self.server.log.append(f"{self.command} {self.path} {status.value}")

    def _error(self, status: HTTPStatus, message: str) -> None:
        """Відповідь з помилкою у форматі {"error": "..."}."""
        self._send(status, {"error": message})

    def _item_id(self) -> int | None:
        """id з адреси /v1/items/{id} або None для іншої адреси."""
        tail = urlsplit(self.path).path.removeprefix(PREFIX + "/")
        return int(tail) if tail.isdigit() else None

    def _is_collection(self) -> bool:
        """Чи звертається запит до колекції /v1/items."""
        return urlsplit(self.path).path == PREFIX

    def _read_item(self) -> Item | None:
        """Запис з тіла запиту; для поганих даних відповідає 400 або 422."""
        length = int(self.headers.get("Content-Length", 0))
        try:
            return Item.from_dict(json.loads(self.rfile.read(length)))
        except json.JSONDecodeError:
            self._error(HTTPStatus.BAD_REQUEST, "тіло запиту не є JSON")
        except (KeyError, TypeError, ValueError) as error:
            self._error(
                HTTPStatus.UNPROCESSABLE_ENTITY, f"некоректний запис: {error}"
            )
        return None

    def do_GET(self) -> None:
        """GET /v1/items[?status=…] і GET /v1/items/{id}."""
        time.sleep(self.server.delay)
        item_id = self._item_id()
        if self._is_collection():
            query = parse_qs(urlsplit(self.path).query)
            items = self.server.repo.list()
            if "status" in query:
                items = [i for i in items if i.status in query["status"]]
            self._send(HTTPStatus.OK, [item.to_dict() for item in items])
        elif item_id is not None and (item := self.server.repo.get(item_id)):
            self._send(HTTPStatus.OK, item.to_dict())
        else:
            self._error(HTTPStatus.NOT_FOUND, f"немає ресурсу {self.path}")

    def do_POST(self) -> None:
        """POST /v1/items: 201 Created і заголовок Location."""
        if not self._is_collection():
            self._error(HTTPStatus.NOT_FOUND, f"немає ресурсу {self.path}")
        elif (item := self._read_item()) is not None:
            stored = self.server.repo.add(item)
            self._send(
                HTTPStatus.CREATED,
                stored.to_dict(),
                location=f"{PREFIX}/{stored.id}",
            )

    def do_PUT(self) -> None:
        """PUT /v1/items/{id}: повна заміна запису."""
        item_id = self._item_id()
        if item_id is None:
            self._error(HTTPStatus.NOT_FOUND, f"немає ресурсу {self.path}")
        elif (item := self._read_item()) is not None:
            item.id = item_id
            try:
                self.server.repo.update(item)
            except KeyError:
                self._error(HTTPStatus.NOT_FOUND, f"немає ресурсу {self.path}")
            else:
                self._send(HTTPStatus.OK, item.to_dict())

    def do_DELETE(self) -> None:
        """DELETE /v1/items/{id}: 204 No Content без тіла."""
        item_id = self._item_id()
        if item_id is not None and self.server.repo.delete(item_id):
            self._send(HTTPStatus.NO_CONTENT)
        else:
            self._error(HTTPStatus.NOT_FOUND, f"немає ресурсу {self.path}")

    def log_message(self, format: str, *args: Any) -> None:
        """Не друкувати кожен запит у stderr: журнал — у server.log."""


def start_server(repo: Repository) -> PlannerApi:
    """Створює сервер і запускає serve_forever у потоці-демоні."""
    server = PlannerApi(repo)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
