# `TaskMethodBoundary` schematics

## Responsibility

```mermaid
flowchart LR
    B[TaskMethodBoundary]
    Q[Request-port declaration]
    A[Ordered argument-port declarations]
    T[Exact fragment transition]
    S[Success-port declaration]
    E[Declared error-port alternatives]
    K[Pure or effectful route declaration]

    B --> Q
    B --> A
    B --> T
    B --> S
    B --> E
    B --> K

    I[Authored invocation]
    I -. targets .-> B
    R[Immutable terminal reference]
    R -. names .-> S
    R -. names .-> E
```

Pure and effectful implementations have different execution obligations. This declaration does not collapse them into one runtime lifecycle.
