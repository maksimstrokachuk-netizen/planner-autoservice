"""SQLite-сховище планувальника, резервне копіювання та фабрика."""

import sqlite3
from collections.abc import Iterable, Sequence
from contextlib import closing
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Final

from planner.models import Item, Status

SCHEMA: Final = """
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(title) > 0),
    category_id INTEGER NOT NULL REFERENCES categories (id),
    amount REAL NOT NULL CHECK (amount > 0),
    day TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('new', 'done', 'cancelled')),
    UNIQUE (title, day)
);
CREATE TABLE IF NOT EXISTS item_tags (
    item_id INTEGER NOT NULL REFERENCES items (id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    PRIMARY KEY (item_id, tag)
);
CREATE INDEX IF NOT EXISTS idx_items_category ON items (category_id);
"""

SELECT_ITEMS: Final = (
    "SELECT i.id, i.title, c.name AS category, i.amount, i.day, i.status "
    "FROM items AS i JOIN categories AS c ON c.id = i.category_id"
)
SCHEMA_VERSION: Final = 1


ORDER_COLUMNS: Final = {
    "day": "i.day",
    "amount": "i.amount",
    "title": "i.title",
}


class SqliteRepository:
    """Репозиторій записів на базі SQLite."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        """Відкриває базу, вмикає зовнішні ключі й створює схему."""
        self.path = Path(path) if str(path) != ":memory:" else None
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        version = self.schema_version()
        if version > SCHEMA_VERSION:
            self._conn.close()
            raise ValueError(
                f"схема бази версії {version} новіша за підтримувану "
                f"({SCHEMA_VERSION}): оновіть planner"
            )
        self._conn.executescript(SCHEMA)
        self._conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def schema_version(self) -> int:
        """Повертає версію схеми з PRAGMA user_version."""
        row = self._conn.execute("PRAGMA user_version").fetchone()
        return int(row[0])

    def close(self) -> None:
        """Закриває з'єднання з базою даних."""
        self._conn.close()

    def _category_id(self, name: str) -> int:
        """Повертає id категорії, створюючи її за потреби."""
        self._conn.execute(
            "INSERT OR IGNORE INTO categories (name) VALUES (?)", (name,)
        )
        row = self._conn.execute(
            "SELECT id FROM categories WHERE name = ?", (name,)
        ).fetchone()
        if row is None:
            raise RuntimeError("не вдалося отримати id категорії")
        return int(row["id"])

    def _save_tags(self, item_id: int, tags: set[str]) -> None:
        """Повністю замінює набір тегів запису."""
        self._conn.execute(
            "DELETE FROM item_tags WHERE item_id = ?", (item_id,)
        )
        self._conn.executemany(
            "INSERT INTO item_tags (item_id, tag) VALUES (?, ?)",
            [(item_id, tag) for tag in sorted(tags)],
        )

    def _insert(self, item: Item) -> Item:
        """Вставляє один запис; транзакцією керує метод-викликач."""
        cursor = self._conn.execute(
            "INSERT INTO items (title, category_id, amount, day, status) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                item.title,
                self._category_id(item.category),
                item.amount,
                item.day.isoformat(),
                item.status.value,
            ),
        )
        stored = replace(item, tags=set(item.tags), id=cursor.lastrowid)
        if stored.id is None:
            raise ValueError("база не призначила запису id")
        self._save_tags(stored.id, stored.tags)
        return stored

    def _load(
        self,
        where: str = "",
        params: Sequence[object] = (),
        order: str = "i.id",
    ) -> list[Item]:
        """Завантажує записи й усі їхні теги двома SQL-запитами."""
        sql = f"{SELECT_ITEMS} {where} ORDER BY {order}"
        rows = self._conn.execute(sql, params).fetchall()
        if not rows:
            return []
        ids = [int(row["id"]) for row in rows]
        placeholders = ", ".join("?" for _ in ids)
        tag_rows = self._conn.execute(
            (
                f"SELECT item_id, tag FROM item_tags "
                f"WHERE item_id IN ({placeholders})"
            ),
            ids,
        ).fetchall()
        tags_by_id: dict[int, set[str]] = {item_id: set() for item_id in ids}
        for tag_row in tag_rows:
            tags_by_id[int(tag_row["item_id"])].add(str(tag_row["tag"]))
        return [
            Item(
                str(row["title"]),
                str(row["category"]),
                float(row["amount"]),
                date.fromisoformat(str(row["day"])),
                Status(str(row["status"])),
                tags_by_id[int(row["id"])],
                int(row["id"]),
            )
            for row in rows
        ]

    def add(self, item: Item) -> Item:
        """Додає один запис в окремій транзакції."""
        with self._conn:
            return self._insert(item)

    def add_many(self, items: Iterable[Item]) -> list[Item]:
        """Додає групу записів атомарно: або всі, або жодного."""
        with self._conn:
            return [self._insert(item) for item in items]

    def get(self, item_id: int) -> Item | None:
        """Повертає запис за id або None."""
        found = self._load("WHERE i.id = ?", (item_id,))
        return found[0] if found else None

    def update(self, item: Item) -> None:
        """Оновлює запис і його теги в одній транзакції."""
        if item.id is None:
            raise KeyError("запис без id не знайдено")
        with self._conn:
            cursor = self._conn.execute(
                "UPDATE items SET title = ?, category_id = ?, amount = ?, "
                "day = ?, status = ? WHERE id = ?",
                (
                    item.title,
                    self._category_id(item.category),
                    item.amount,
                    item.day.isoformat(),
                    item.status.value,
                    item.id,
                ),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"запис #{item.id} не знайдено")
            self._save_tags(item.id, item.tags)

    def delete(self, item_id: int) -> bool:
        """Видаляє запис; теги видаляються через ON DELETE CASCADE."""
        with self._conn:
            cursor = self._conn.execute(
                "DELETE FROM items WHERE id = ?", (item_id,)
            )
            return cursor.rowcount == 1

    def find(
        self, status: Status, min_amount: float, order: str
    ) -> list[Item]:
        """Відбирає записи за статусом і сумою з безпечним сортуванням."""
        try:
            column = ORDER_COLUMNS[order]
        except KeyError:
            raise ValueError(
                f"недопустиме поле сортування: {order!r}"
            ) from None
        return self._load(
            "WHERE i.status = ? AND i.amount >= ?",
            (status.value, min_amount),
            f"{column}, i.id",
        )

    def search(self, text: str) -> list[Item]:
        """Шукає фрагмент назви через параметризований LIKE."""
        return self._load("WHERE i.title LIKE ?", (f"%{text}%",))

    def totals(self) -> dict[str, float]:
        """Повертає суми amount за категоріями."""
        rows = self._conn.execute(
            "SELECT c.name AS category, ROUND(SUM(i.amount), 2) AS total "
            "FROM items AS i JOIN categories AS c ON c.id = i.category_id "
            "GROUP BY c.name ORDER BY total DESC, c.name"
        ).fetchall()
        return {str(row["category"]): float(row["total"]) for row in rows}

    def table_sizes(self) -> dict[str, int]:
        """Повертає кількість рядків у кожній таблиці схеми."""
        names = self._conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name IN ('categories', 'items', 'item_tags') ORDER BY name"
        ).fetchall()
        sizes: dict[str, int] = {}
        for row in names:
            table = str(row["name"])
            # Назви таблиць беруться лише з контрольованого
            # системного каталогу SQLite.
            sizes[table] = int(
                self._conn.execute(
                    f'SELECT COUNT(*) FROM "{table}"'
                ).fetchone()[0]
            )
        return sizes

    def list(self) -> list[Item]:
        """Повертає всі записи в порядку id."""
        return self._load()


class SqliteBackup:
    """Створює резервну копію файла бази SQLite."""

    def __init__(self, source: Path) -> None:
        """Визначає ім'я резервного файла поруч із джерелом."""
        self.source = source
        self.path = source.with_name(source.stem + ".backup.db")

    def make_backup(self, items: list[Item]) -> str:
        """Копіює всю базу й повертає кількість записів у копії."""

        with (
            closing(sqlite3.connect(self.source)) as source,
            closing(sqlite3.connect(self.path)) as target,
        ):
            source.backup(target)
            count = int(
                target.execute("SELECT COUNT(*) FROM items").fetchone()[0]
            )
        return f"база {self.path.name}, записів {count}"


class SqliteStorageFactory:
    """Фабрика SQLite-репозиторію та резервного копіювання."""

    def __init__(self, path: Path) -> None:
        """Зберігає шлях до файла бази."""
        self.path = path

    def create_repository(self) -> SqliteRepository:
        """Створює репозиторій SQLite."""
        return SqliteRepository(self.path)

    def create_backup(self) -> SqliteBackup:
        """Створює об'єкт резервного копіювання."""
        return SqliteBackup(self.path)
