# `RunHistory` schematics

## Responsibility

This diagram shows the immutable inputs and reconstructed validation state.

```mermaid
flowchart LR
    KEY[HistoryKey]
    REPO[RepositoryReference]
    EVENTS[Ordered HistoryEvent tuple]
    RUN[RunHistory]
    CHAIN[Predecessor-chain validation]
    SEM[Semantic fold]
    STATE[Marking, count, pending occurrence/attempt state]

    KEY --> RUN
    REPO --> RUN
    EVENTS --> RUN
    RUN --> CHAIN
    RUN --> SEM
    SEM --> STATE
```

The reconstructed state exists only during validation. It is not persisted as a
second scheduler or mutable run snapshot.
