# `StartAuthorizationAdmitter` schematics

## Responsibility

```mermaid
sequenceDiagram
    participant E as WorkflowEffectfulEngine
    participant A as StartAuthorizationAdmitter
    participant B as Application grant adapter
    E->>A: admit exact correlated current attempt
    A->>B: evaluate current application and effect grants
    B-->>A: ADMITTED, NOT_ADMITTED_OR_STALE, or INDETERMINATE
    A->>A: validate every result correlation field
    A-->>E: closed non-effecting result
```

The call occurs only after direct generic intent linkage and pristine owner
preparation. A result is scoped to the exact current tuple and is not retained
as a reusable start right. The operation owner performs its own entry-time
state and authority checks independently.
