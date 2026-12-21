# Конвеєр CI та випуск

```mermaid
flowchart TB
  subgraph Developer[Розробник]
    A((commit)) --> B[push / pull request]
  end
  subgraph GitHub[GitHub Actions]
    B --> F{{fork}}
    F --> U[Ubuntu + Python 3.12]
    F --> M[Ubuntu + Python 3.13]
    F --> X[macOS + Python 3.12]
    F --> Y[macOS + Python 3.13]
    U --> J((join))
    M --> J
    X --> J
    Y --> J
    J --> D{усі завдання успішні?}
    D -->|так| C[build wheel і sdist]
    C --> E[upload-artifact]
    D -->|ні| R[виправити код]
  end
```

Порядок релізу: 1) перевірити тести й аналіз; 2) злити feature/states; 3) оновити CHANGELOG; 4) створити коміт chore(release): 1.0.0 і тег v1.0.0; 5) опублікувати тег та перевірити зелений CI.
