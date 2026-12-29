# `WorkflowEffectfulScheduler` schematics

## Responsibility

```mermaid
sequenceDiagram
    participant E as WorkflowEffectfulEngine or WorkflowEffectfulReplay
    participant S as WorkflowEffectfulScheduler
    participant K as Shared scheduling kernel
    participant P as WorkflowEffectfulPlan

    E->>S: execute(plan, current marking)
    S->>K: observe definition and marking
    K-->>S: enablement and selection
    S->>P: lookup selected binding
    P-->>S: exact effectful binding or routing None
    S-->>E: immutable closed decision
```

Live execution and retained replay use the same scheduling decision contract.
The scheduler itself never appends history, fires a transition, or invokes an
owner.
