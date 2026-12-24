# `WorkflowEffectfulEngine` schematics

## Responsibility

The class-level diagram emphasizes the three-part possible-entry fence. Owner
preparation precedes generic intent linkage. Application admission is evaluated
only after direct linkage and pristine owner evidence, immediately before the
sole public owner-start call.

```mermaid
flowchart LR
    O[Occurrence retained] --> M[Inputs materialized]
    M --> I[Attempt and SDK intent derived]
    I --> P[Owner prepare plus disposition]
    P --> L[Generic intent link proposed]
    L -->|non-new| W[Wait with zero starts]
    L -->|direct APPENDED| D{Newly registered pristine?}
    D -->|no| W
    D -->|yes| G[Evaluate current authorization]
    G -->|not admitted or indeterminate| W
    G -->|ADMITTED| S[Owner start once]
    S --> OL[Generic outcome link]
    OL --> N[Non-success pause]
    OL --> A[Success admission and CPN firing]
```

The wait branch is mandatory after restart because generic Workflow history
cannot determine whether a previous process crossed the owner boundary. Neither
preparation nor authorization evidence is reusable as a later invocation right.
