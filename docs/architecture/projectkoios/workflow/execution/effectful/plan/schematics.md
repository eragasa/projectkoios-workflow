# `effectful.plan` schematics

## Responsibility

```mermaid
flowchart TD
    C[WorkflowExecutionPlanClosure]
    R[Declared root plan]
    P[CPN execution profile]
    D[Compiled CPN definition]
    B[Effectful binding tuple]
    A[WorkflowEffectfulPlan admission]
    I[Exact binding index]

    C --> R
    R --> P
    R --> D
    R --> B
    C --> A
    P --> A
    D --> A
    B --> A
    A --> I
```

Pure bindings, child-plan bindings, incompatible profiles, absent transitions,
and noncanonical terminal-place inputs fail before scheduling observation.
