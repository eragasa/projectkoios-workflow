# `WorkflowEffectfulEngine` schematics

## Responsibility

The class-level diagram emphasizes the possible-entry fence. Owner preparation
precedes generic intent linkage, while owner start follows only the direct
new-append acknowledgement produced during the current coordination call.

```mermaid
flowchart LR
    O[Occurrence retained] --> M[Inputs materialized]
    M --> I[Attempt and SDK intent derived]
    I --> P[Owner prepare]
    P --> L[Generic intent link proposed]
    L -->|direct APPENDED| S[Owner start once]
    L -->|idempotent or readback| W[Wait for evidence]
    S --> OL[Generic outcome link]
    OL --> N[Non-success pause]
    OL --> A[Success admission and CPN firing]
```

The wait branch is mandatory after restart because generic Workflow history
cannot determine whether a previous process crossed the owner boundary.
