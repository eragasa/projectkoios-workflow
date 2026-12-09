# `projectkoios.workflow.sdk.task` schematics

## Responsibility

```mermaid
flowchart TD
    M[projectkoios.tasks.base.Task]
    T[SDK Task]
    F[CpnFragment]
    B[Constructor and method boundaries]
    C[Parent-local connections and exports]
    K[Child Task mapping]
    W[Workflow separate execution boundary]
    P[Workflow compiler]

    M -->|nominal subclass| T
    F --> T
    B --> T
    C --> T
    K --> T
    T --> W
    T --> P
    W --> P
```

Boundary declarations, composition records, and runtime execution are separate concerns. Compilation consumes immutable Task source state; runtime does not call or persist the Python Task object.
