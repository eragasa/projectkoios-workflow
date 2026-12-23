# `WorkflowEffectfulScheduler` schematics

## Responsibility

```mermaid
sequenceDiagram
    participant E as EEA-3 future engine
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

The future engine reference shows the intended consumer only; EEA-2 implements
no engine loop, history append, firing, or owner invocation.
