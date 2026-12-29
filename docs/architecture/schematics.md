# Architecture documentation schematics

## Responsibility

The hierarchy mirrors implemented Python ownership while separating canonical
CPN semantics, Workflow compilation, and pure/effectful execution boundaries.

```mermaid
flowchart TD
    A[docs/architecture]
    P[projectkoios]
    PN[petrinet]
    CPN[cpn canonical model]
    BIND[binding state]
    SN[snakes restricted adapter]
    W[workflow]
    SDK[sdk and Task boundaries]
    COMP[compilation]
    EXEC[execution]
    PURE[pure]
    EFFECT[effectful execution and admission]
    RUNTIME[runtime compatibility]
    PER[persistence]

    A --> P
    P --> PN
    PN --> CPN
    CPN --> BIND
    PN --> SN
    P --> W
    W --> SDK
    W --> COMP
    W --> EXEC
    EXEC --> PURE
    EXEC --> EFFECT
    W --> RUNTIME
    W --> PER
```

```mermaid
flowchart LR
    I[index.md ownership and exclusions]
    S[schematics.md relationships and control flow]
    M[implementation.md source and test mapping]
    R[Architecture review]

    I --> R
    S --> R
    M --> R
```

Tree shape documents responsibility; it does not by itself establish release,
deployment, compatibility, owner authority, or production adoption.
