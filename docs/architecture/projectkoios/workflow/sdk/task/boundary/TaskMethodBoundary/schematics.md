# `TaskMethodBoundary` schematics

## Responsibility

```mermaid
flowchart TD
    K{TaskMethodRouteKind}
    P[PURE]
    X[EFFECTFUL]
    B[TaskMethodBoundary]
    Q[Request-port declaration]
    A[Ordered argument-port declarations]
    T[Exact fragment transition]
    S[Success-port declaration]
    E[Declared error-port alternatives]
    PF[Requires exact pure Firer selection]
    XF[Requires exact effectful method selection]

    K --> P
    K --> X
    K --> B
    B --> Q
    B --> A
    B --> T
    B --> S
    B --> E
    P --> PF
    X --> XF

    I[Authored invocation]
    I -. targets .-> B
    R[Immutable terminal reference]
    R -. names .-> S
    R -. names .-> E
```

The enum is the first closed classification. It determines compiler lowering,
but it does not create a shared Action superclass or place runtime lifecycle
state inside the authored Task method boundary.
