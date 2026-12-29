# `projectkoios.workflow.execution` schematics

## Responsibility

This document shows the separation between compiler authority, canonical CPN
state, the shared scheduling kernel, and route-specific execution boundaries.

```mermaid
flowchart LR
    SRC[Accepted Task and Workflow source]
    COMP[WorkflowCompiler]
    PLAN[Closed execution plan and exact bindings]
    CPN[Canonical CPN marking]
    KERNEL[execution._scheduling]
    PURE[execution.pure]
    EFFECT[effectful plan scheduler replay engine]
    APP[Application repository, materializer and current authorization]
    OWNER[Owner-controlled host and journal]

    SRC --> COMP
    COMP --> PLAN
    PLAN --> PURE
    PLAN --> EFFECT
    CPN --> KERNEL
    KERNEL --> PURE
    KERNEL --> EFFECT
    EFFECT -. nominal ports .-> APP
    EFFECT -. prepared intent and validated outcome .-> OWNER
    PURE -.-|never invokes| OWNER
```

The shared kernel only observes enablement and selection. Pure execution fires
its admitted routes. Effectful replay deterministically refires retained
evidence without invoking the host. Live `prepare` precedes intent linkage.
Public `start` requires a direct `APPENDED` link, `NEWLY_REGISTERED_PRISTINE`
preparation, and an immediately evaluated, exactly correlated `ADMITTED`
result. The host independently rechecks state and authority at entry.

```mermaid
flowchart TD
    M[Current canonical marking]
    K[Shared scheduling kernel]
    S{Route-specific classification}
    P[Pure scheduler and firer]
    E[Effectful scheduler decision]
    R[Effectful replay]
    B[Bounded effectful engine]

    M --> K
    K --> S
    S -->|PURE| P
    S -->|EFFECTFUL| E
    E --> R
    E --> B
    R -->|validate retained firing| M
    B -->|commit at most one transition| M
```

No state beside the canonical marking may become an alternative scheduler.
