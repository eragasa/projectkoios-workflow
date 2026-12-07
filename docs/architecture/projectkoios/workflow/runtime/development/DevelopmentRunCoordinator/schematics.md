# `DevelopmentRunCoordinator` schematics

## Responsibility

Show the coordinator's single-writer runtime-history and external-effect
boundaries for one operation at a time.

## Implemented operation boundary

```mermaid
sequenceDiagram
    participant C as DevelopmentRunCoordinator
    participant H as WorkflowRuntimeRepository
    participant S as SnakesExecutionEngine
    participant E as DevelopmentEffectPort

    C->>H: load verified runtime history
    H-->>C: latest canonical DevelopmentRunState
    C->>S: semantically re-fire retained history
    S-->>C: exact retained head verified
    C->>S: enabled bindings and next exact firing
    S-->>C: canonical successor marking
    C->>H: compare-and-append transition event
    alt committed request awaits result
        C->>E: observe exact request identity
        alt result absent
            C->>E: idempotent dispatch
        end
        E-->>C: exact structured result
        C->>H: compare-and-append result event
    else retained result awaits admission
        C->>S: fire explicit admission transition
        C->>H: compare-and-append transition event
    end
```

No storage transaction spans an external operation. A later coordinator call
admits a retained result through a distinct SNAKES firing. The implemented net
stops at `human_decision_required`; human-decision retention and admission are
not part of this candidate.
