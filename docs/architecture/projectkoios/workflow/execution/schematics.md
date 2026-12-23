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
    EFFECT[execution.effectful]
    APP[Application-composed repository and materializer]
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

The shared kernel only observes enablement and selection. Pure execution may
fire its admitted routes; EEA-2 effectful execution stops at classification and
never invokes the dotted owner boundary.

```mermaid
flowchart TD
    M[Current canonical marking]
    K[Shared scheduling kernel]
    S{Route-specific classification}
    P[Pure scheduler and firer]
    E[Effectful scheduler decision]

    M --> K
    K --> S
    S -->|PURE| P
    S -->|EFFECTFUL| E
    E -.-|no EEA-2 advancement| M
```

No state beside the canonical marking may become an alternative scheduler.
