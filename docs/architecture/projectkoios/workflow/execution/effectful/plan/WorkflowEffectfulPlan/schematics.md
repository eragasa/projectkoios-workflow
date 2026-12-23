# `WorkflowEffectfulPlan` schematics

## Responsibility

```mermaid
sequenceDiagram
    participant C as Compiler closure
    participant P as WorkflowEffectfulPlan
    participant S as Effectful scheduler

    C->>P: exact closure and terminal places
    P->>P: validate root, profile, routes, membership
    P-->>S: definition and exact binding index
    S->>P: effectful_task_method_binding(selected binding)
    P-->>S: exact compiler binding or routing None
```

No owner or persistence boundary participates in plan admission or lookup.
