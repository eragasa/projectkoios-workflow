# Historical `AbstractTask` schematic

## Responsibility

```mermaid
flowchart TD
    A[AbstractTask proposal]
    M[projectkoios.tasks.base.Task]
    T[sdk.task.Task]
    C[Immutable mini CPN net]

    A -. superseded .-> T
    M -->|nominal subclass| T
    C --> T
```

The dotted edge records a design replacement, not compatibility. The released namespace must not contain `AbstractTask`.
