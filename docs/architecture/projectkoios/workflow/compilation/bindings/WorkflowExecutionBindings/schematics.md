# `WorkflowExecutionBindings` schematic

## Responsibility

```mermaid
flowchart TD
    P[Workflow execution plan]
    PF[Pure method semantic bindings]
    EF[Effectful method semantic bindings]
    CW[Child Workflow plan bindings]
    PD[Pure deployment records]
    CD[Child deployment records]
    B[WorkflowExecutionBindings]
    I[Effectful method intents]
    H[Owner-controlled effect host]

    P --> PF
    P --> EF
    P --> CW
    PF --> PD
    CW --> CD
    PD --> B
    CD --> B
    EF --> I
    I -. outside Workflow bindings .-> H
```

Deployment linkage can substitute neither plan-selected pure semantics nor child
targets. Effectful host execution remains explicitly outside the artifact.
