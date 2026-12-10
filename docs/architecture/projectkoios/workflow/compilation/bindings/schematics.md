# `projectkoios.workflow.compilation.bindings` schematic

## Responsibility

```mermaid
flowchart TD
    P[WorkflowExecutionPlan]
    PB[Plan-selected pure bindings]
    EB[Plan-selected effectful bindings]
    CB[Plan-selected child Workflow bindings]
    PD[Pure deployment descriptors]
    CD[Child-plan deployment descriptors]
    L[WorkflowExecutionBindingsConstructor]
    B[WorkflowExecutionBindings]
    EI[Effectful method intent construction]
    EH[Owner-controlled effect host]

    P --> PB
    P --> EB
    P --> CB
    PB --> L
    CB --> L
    PD --> L
    CD --> L
    L --> B
    EB --> EI
    EI -. outside Workflow deployment binding .-> EH
```

Workflow deployment bindings cover only Workflow-controlled pure and child
linkage. Effectful host placement and execution remain outside this artifact.
