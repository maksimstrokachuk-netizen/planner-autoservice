# Planner Autoservice

Планувальник записів «Автосервіс» для обліку ремонтів, діагностики, шиномонтажу та витрат. Версія 1.0.0.

## Встановлення

```powershell
python -m pip install dist/planner_autoservice-1.0.0-py3-none-any.whl
planner --version
```

Або `pipx install dist/planner_autoservice-1.0.0-py3-none-any.whl`.

## Приклади

```console
planner add "Заміна мастила" -c "ремонт двигуна" -a 2400
planner list --sort day
planner done 1
planner reopen 1
planner cancel 1
planner stats
```

Стани: `new`, `done`, `cancelled`; дозволені переходи описано у [docs/states.md](docs/states.md). Типова база Windows: `%LOCALAPPDATA%\planner\planner.db`; Linux/macOS: `~/.local/share/planner/planner.db`.

## Розробка

```console
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
pytest --cov
ruff check src tests
mypy src tests
python tools/release_check.py
```

Архітектура: [docs/architecture.md](docs/architecture.md). CI: [docs/ci.md](docs/ci.md). Вимоги: [docs/requirements.md](docs/requirements.md). Історія змін: [CHANGELOG.md](CHANGELOG.md).

Ліцензія Apache-2.0.

Короткі теоретичні висновки до практичних завдань 1–12: [docs/lab15_tasks_answers.md](docs/lab15_tasks_answers.md).

## Практичні фрагменти ЛР №15

Поруч із репозиторієм у повному архіві є папка `Lab_15/`: `task01.py`–`task11.py` і `errors/e01.py`–`errors/e10.py` для завдання 12. Інструкція запуску — `Lab_15/README.md`.
