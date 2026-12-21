# Вимоги до Planner Autoservice 1.0.0

| ID | Вимога | Пріоритет | Перевірка |
|---|---|---|---|
| F-01 | Імпорт записів автосервісу | Must | `test_cli.py::test_import_bad_line` |
| F-02 | Фільтрація, сортування та експорт | Must | `test_query.py` |
| F-03 | Перехід new → done/cancelled | Must | `test_states.py::test_allowed_transitions` |
| F-04 | Повернення done/cancelled → new | Must | `test_states.py::test_service_sequence` |
| F-05 | Заборонені переходи не змінюють стан | Must | `test_states.py::test_forbidden_transitions` |
| NF-01 | Покриття інструкцій і гілок ≥80% | Must | `pytest --cov` |
| NF-02 | Ubuntu/macOS × Python 3.12/3.13 | Must | GitHub Actions matrix |
| NF-03 | Встановлення з wheel | Must | `python tools/release_check.py` |
| NF-04 | Версія схеми SQLite = 1 | Must | `test_storage.py::test_sqlite_schema_version` |
