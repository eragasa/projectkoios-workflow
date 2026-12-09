# `TaskConstructorBoundary` schematics

## Responsibility

```mermaid
flowchart LR
    B[TaskConstructorBoundary]
    A[Ordered argument-port declarations]
    C[Initial control-port declaration]
    E[Declared admission-error ports]

    B --> A
    B --> C
    B --> E

    V[Supplied values or references]
    X[Separate bindings or connections]
    V --> X
    X -. targets .-> A
```

The boundary is static. Values and references are supplied separately and do not participate in the boundary identity.
