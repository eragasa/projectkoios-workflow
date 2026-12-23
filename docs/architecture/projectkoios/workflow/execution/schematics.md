# `projectkoios.workflow.execution` schematics

## Responsibility

This document shows the separation between compiler authority, canonical CPN
state, pure execution, and the effectful identity/history foundation.

```mermaid
flowchart LR
    SRC[Accepted Task and Workflow source]
    COMP[WorkflowCompiler]
    PLAN[Closed execution plan and exact bindings]
    CPN[Canonical CPN marking]
    PURE[execution.pure]
    EFFECT[execution.effectful]
    APP[Application-composed repository and materializer]
    OWNER[Owner-controlled host and journal]

    SRC --> COMP
    COMP --> PLAN
    PLAN --> PURE
    PLAN --> EFFECT
    CPN --> PURE
    CPN -. identity and validation context .-> EFFECT
    EFFECT -. nominal ports .-> APP
    EFFECT -. prepared intent and validated outcome .-> OWNER
    PURE -.-|never invokes| OWNER
```

The solid CPN path represents executable pure behavior. Dotted effectful edges
represent immutable correlation and future host composition, not scheduling or
owner invocation in EEA-1.

```mermaid
flowchart TD
    M[Current canonical marking]
    S{Route selected by compiled plan}
    P[Pure scheduler and firer]
    E[Effectful occurrence/history boundary]

    M --> S
    S -->|PURE| P
    S -->|EFFECTFUL in later engine slice| E
    E -.- M
```

No state beside the canonical marking may become an alternative scheduler.
