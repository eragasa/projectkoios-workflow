# `DevelopmentRunCoordinator` schematics

## Responsibility

```mermaid
sequenceDiagram
    participant C as DevelopmentRunCoordinator
    participant R as DevelopmentRunRepository
    participant S as SnakesExecutionEngine
    participant E as ExternalEffectPort
    participant H as Human decision authority

    C->>R: load(run identity, expected revision)
    R-->>C: canonical definition, marking, retained results
    C->>S: enabled_bindings(definition, marking)
    S-->>C: canonical bindings
    C->>C: deterministic selection
    C->>S: fire(definition, marking, selected binding)
    S-->>C: canonical firing result
    C->>R: compare-and-swap commit
    alt successor contains effect request
        C->>E: dispatch retained effect identity
        E-->>C: settled structured result
        C->>R: retain result idempotently
    else required human decision arrives
        H-->>C: externally issued HumanDecisionReference
        C->>R: validate and retain decision reference
    end
```

A later coordinator call admits a retained external result or human decision reference through a distinct selected SNAKES firing. Technical review cannot create the human reference. No database transaction spans an external operation.
