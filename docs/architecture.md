# Архітектура та розгортання

Шари: CLI (`planner.cli`), сервіс і команди (`service`, `commands`), домен (`models`), сховища (`storage`, `database`), адаптери REST та експорту. Пакет постачається у src-layout.

```mermaid
flowchart TB
  subgraph Dev[device: комп'ютер розробника]
    V[.venv] --> S[src/planner + tests]
    S --> W[wheel і sdist]
  end
  subgraph GH[device: GitHub]
    R[репозиторій] --> Runner[runner матриці CI]
    Runner --> Art[wheel + sdist]
  end
  subgraph User[device: комп'ютер користувача]
    P[pipx] --> CLI[команда planner]
    CLI --> DB[(каталог даних / planner.db)]
  end
  W --> R
  Art --> P
```
