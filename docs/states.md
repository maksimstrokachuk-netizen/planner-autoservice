# Діаграма станів запису

```mermaid
stateDiagram-v2
  [*] --> Exists
  state Exists {
    [*] --> new
    new --> done: done
    new --> cancelled: cancel
    done --> new: reopen / undo
    cancelled --> new: reopen / undo
  }
  Exists --> [*]: remove [підтверджено]
```

| Зі стану | Подія | У стан | Тест |
|---|---|---|---|
| new | done | done | `test_allowed_transitions` |
| new | cancel | cancelled | `test_allowed_transitions` |
| done | reopen | new | `test_service_sequence` |
| cancelled | reopen | new | `test_service_sequence` |

Заборонено: new→new, done→done, done→cancelled, cancelled→cancelled, cancelled→done.

Скасування останньої команди (`undo`) також виконує перехід назад лише тоді, коли він дозволений таблицею.
