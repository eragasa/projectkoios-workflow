# `RunHistoryRepository` schematics

## Responsibility

```mermaid
sequenceDiagram
    participant W as Workflow
    participant R as RunHistoryRepository
    participant B as Concrete backend
    W->>R: load(history_key, maximum_event_count)
    R->>B: bounded adapter load
    B-->>R: closed HistoryLoadResult
    R-->>W: correlated bounded result
    W->>R: compare_and_append(history_key, expected_head, event)
    R->>B: adapter compare-and-append
    B-->>R: closed HistoryAppendResult
    R-->>W: exact acknowledgement or failure
```

Final public validation surrounds both adapter hooks and prevents a backend from
changing stream or repository authority.
