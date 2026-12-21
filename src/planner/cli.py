"""Консольний інтерфейс planner та корінь композиції застосунку."""

import argparse
import json
import logging
import os
import sqlite3
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from enum import IntEnum
from pathlib import Path
from typing import Final

from planner import __version__
from planner.config import (
    FORMATS,
    STORAGES,
    ConfigError,
    Settings,
    load_settings,
)
from planner.database import SqliteRepository
from planner.events import EVENTS, EventBus
from planner.exporters import create_exporter
from planner.logging_setup import log_event, setup_logging
from planner.models import Item, Status
from planner.query import ItemQueryBuilder
from planner.service import PlannerService
from planner.sorting import SORTERS, get_sorter
from planner.stats import count_by_status, summarize
from planner.storage import Repository, create_storage

log = logging.getLogger(__name__)
HISTORY_SIZE: Final = 10
VERBOSITY: Final[dict[int, str]] = {1: "INFO", 2: "DEBUG"}
MARKS: Final[dict[Status, str]] = {
    Status.NEW: " ",
    Status.DONE: "x",
    Status.CANCELLED: "-",
}
YES: Final = frozenset({"y", "yes", "т", "так"})
ERRORS: Final = (KeyError, ValueError, OSError, sqlite3.Error)


class ExitCode(IntEnum):
    """Коди завершення консольної програми."""

    OK = 0
    ERROR = 1
    USAGE = 2


@dataclass(frozen=True)
class App:
    """Залежності, потрібні обробникам підкоманд."""

    settings: Settings
    repo: Repository
    service: PlannerService


Handler = Callable[[App, argparse.Namespace], int]


def format_item(item: Item) -> str:
    """Форматує один запис автосервісу для команди list."""
    return (
        f"[{MARKS[item.status]}] №{item.id} {item.day} {item.title} "
        f"({item.category}) {item.amount:g}"
    )


def cmd_import(app: App, args: argparse.Namespace) -> int:
    """Імпортує записи з текстового файлу, пропускаючи некоректні рядки."""
    imported = 0
    skipped = 0
    for number, line in enumerate(
        args.file.read_text(encoding="utf-8").splitlines(), 1
    ):
        if not line.strip():
            continue
        try:
            item = Item.from_line(line)
        except ValueError as error:
            log.warning("рядок %d пропущено: %s", number, error)
            skipped += 1
            continue
        app.service.add(item)
        imported += 1
    print(f"Імпортовано записів: {imported}, пропущено: {skipped}")
    return int(ExitCode.OK)


def cmd_add(app: App, args: argparse.Namespace) -> int:
    """Створює запис автосервісу та додає його через сервісний шар."""
    item = Item(
        title=args.title,
        category=args.category,
        amount=args.amount,
        day=args.day or app.settings.today,
        tags=set(args.tag),
    )
    stored = app.service.add(item)
    print(f"Додано запис №{stored.id}")
    return int(ExitCode.OK)


def cmd_list(app: App, args: argparse.Namespace) -> int:
    """Відбирає та показує записи за умовами командного рядка."""
    builder = ItemQueryBuilder().min_amount(args.min_amount)
    if args.status is not None:
        builder.with_status(args.status)
    items = builder.build().apply(app.repo.list())
    if args.overdue:
        items = [item for item in items if item.is_overdue(app.settings.today)]
    items = get_sorter(args.sort, app.settings.today)(items)
    if not items:
        print("Записів не знайдено", file=sys.stderr)
    elif args.json:
        print(
            json.dumps(
                [item.to_dict() for item in items],
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        for item in items:
            print(format_item(item))
    return int(ExitCode.OK)


CHANGES: Final[dict[str, tuple[str, str]]] = {
    "done": ("позначити записи виконаними", "виконано"),
    "cancel": ("скасувати записи", "скасовано"),
    "reopen": ("повернути записи в стан new", "відновлено"),
}


def cmd_change(app: App, args: argparse.Namespace) -> int:
    """Виконує одну з команд зміни стану для переданих id."""
    method = {
        "done": app.service.complete,
        "cancel": app.service.cancel,
        "reopen": app.service.reopen,
    }[args.command]
    for item_id in args.ids:
        item = method(item_id)
        print(f"Запис №{item.id} {CHANGES[args.command][1]}")
    return int(ExitCode.OK)


def cmd_remove(app: App, args: argparse.Namespace) -> int:
    """Видаляє запис після підтвердження або з параметром --yes."""
    item = app.repo.get(args.id)
    if item is None:
        raise KeyError(f"запис #{args.id} не знайдено")
    if not args.yes:
        try:
            answer = input(f"Видалити запис №{args.id} «{item.title}»? [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in YES:
            print("Скасовано", file=sys.stderr)
            return int(ExitCode.ERROR)
    if not app.repo.delete(args.id):
        raise KeyError(f"запис #{args.id} не знайдено")
    log.info("видалено запис №%s", args.id)
    print(f"Видалено запис №{args.id}")
    return int(ExitCode.OK)


def cmd_export(app: App, args: argparse.Namespace) -> int:
    """Експортує записи у stdout або в указаний файл."""
    fmt = args.format or app.settings.export_format
    items = app.service.items(get_sorter("day", app.settings.today))
    content = create_exporter(fmt).export(items)
    if args.output is None:
        print(content)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content + "\n", encoding="utf-8")
        print(
            f"Експортовано записів: {len(items)} у {args.output.name} ({fmt})"
        )
    return int(ExitCode.OK)


def cmd_stats(app: App, _args: argparse.Namespace) -> int:
    """Виводить загальну статистику, розподіл за статусами й категоріями."""
    items = app.repo.list()
    summary = summarize(items)
    print(
        f"Записів: {summary.quantity}, сума: {summary.total:.2f}, "
        f"середня: {summary.average:.2f}"
    )
    counts = count_by_status(items)
    print(
        "Статуси: "
        + ", ".join(f"{status.value} {counts[status]}" for status in Status)
    )
    categories: dict[str, list[Item]] = {}
    for item in items:
        categories.setdefault(item.category, []).append(item)
    for category, group in sorted(categories.items()):
        print(f"{category}: {len(group)}, {sum(x.amount for x in group):.2f}")
    return int(ExitCode.OK)


def build_parser() -> argparse.ArgumentParser:
    """Створює головний argparse-парсер і сім обов'язкових підкоманд."""
    parser = argparse.ArgumentParser(
        prog="planner",
        description="Планувальник записів: облік, відбір, експорт.",
        epilog="Приклад: planner --db items.db list -s new --sort amount",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "--config", type=Path, help="файл TOML (PLANNER_CONFIG)"
    )
    parser.add_argument(
        "--storage", choices=STORAGES, help="тип сховища (PLANNER_STORAGE)"
    )
    parser.add_argument(
        "--db", dest="path", type=Path, help="шлях до бази (PLANNER_PATH)"
    )
    parser.add_argument(
        "--log-file", type=Path, help="файл журналу (PLANNER_LOG_FILE)"
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="докладність журналу: INFO/DEBUG (PLANNER_LOG_LEVEL)",
    )
    sub = parser.add_subparsers(
        dest="command", required=True, metavar="COMMAND"
    )

    imp = sub.add_parser(
        "import", help="імпортувати записи з текстового файлу"
    )
    imp.add_argument("file", type=Path)
    imp.set_defaults(func=cmd_import)

    add = sub.add_parser("add", help="додати запис автосервісу")
    add.add_argument("title")
    add.add_argument("-c", "--category", required=True)
    add.add_argument("-a", "--amount", type=float, required=True)
    add.add_argument("-d", "--day", type=date.fromisoformat)
    add.add_argument("-t", "--tag", action="append", default=[])
    add.set_defaults(func=cmd_add)

    show = sub.add_parser("list", help="переглянути записи")
    show.add_argument("-s", "--status", type=Status, choices=list(Status))
    show.add_argument("--min", dest="min_amount", type=float, default=0)
    show.add_argument("--sort", choices=[*SORTERS, "urgency"], default="day")
    show.add_argument("--overdue", action="store_true")
    show.add_argument("--json", action="store_true")
    show.set_defaults(func=cmd_list)

    for command, (help_text, _word) in CHANGES.items():
        change = sub.add_parser(command, help=help_text)
        change.add_argument("ids", type=int, nargs="+", metavar="ID")
        change.set_defaults(func=cmd_change)

    remove = sub.add_parser("remove", help="видалити запис")
    remove.add_argument("id", type=int)
    remove.add_argument("-y", "--yes", action="store_true")
    remove.set_defaults(func=cmd_remove)

    export = sub.add_parser("export", help="експортувати записи")
    export.add_argument("format", nargs="?", choices=FORMATS)
    export.add_argument("-o", "--output", type=Path)
    export.set_defaults(func=cmd_export)

    stats = sub.add_parser("stats", help="показати статистику")
    stats.set_defaults(func=cmd_stats)
    return parser


def describe(error: Exception) -> str:
    """Формує коротке повідомлення без лапок навколо KeyError."""
    if isinstance(error, KeyError) and error.args:
        return str(error.args[0])
    return str(error)


def run(settings: Settings, args: argparse.Namespace) -> int:
    """Створює сховище, шину подій і сервіс, викликає підкоманду."""
    if settings.storage != "memory":
        settings.path.parent.mkdir(parents=True, exist_ok=True)
    factory = create_storage(settings.storage, settings.path)
    repo = factory.create_repository()
    bus = EventBus()
    for event in EVENTS:
        bus.subscribe(event, log_event)
    service = PlannerService(repo, bus, HISTORY_SIZE)
    app = App(settings, repo, service)
    try:
        handler: Handler = args.func
        return handler(app, args)
    finally:
        if isinstance(repo, SqliteRepository):
            repo.close()


def main(
    argv: Sequence[str] | None = None,
    environ: Mapping[str, str] | None = None,
) -> int:
    """Розбирає CLI, перевіряє налаштування, запускає журнал і команду."""
    args = build_parser().parse_args(argv)
    cli = {**vars(args), "log_level": VERBOSITY.get(min(args.verbose, 2))}
    try:
        settings = load_settings(
            cli, os.environ if environ is None else environ
        )
    except ConfigError as error:
        print(f"planner: помилка налаштувань: {error}", file=sys.stderr)
        return int(ExitCode.USAGE)
    setup_logging(settings.log_level, settings.log_file)
    log.debug("planner %s, налаштування: %s", __version__, settings)
    try:
        return run(settings, args)
    except ERRORS as error:
        print(f"Помилка: {describe(error)}", file=sys.stderr)
        log.debug("подробиці помилки", exc_info=True)
        return int(ExitCode.ERROR)
