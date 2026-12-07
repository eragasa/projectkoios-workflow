# `TaskDefinition` schematic

## Responsibility

```mermaid
flowchart TD
    M[Mothership Task revision reference]
    T[TaskDefinition legacy name<br/>Workflow execution-role projection]
    A[Atomic execution variant]
    W[Workflow composite execution variant]
    P[Pure Firer descriptor]
    E[Effect lifecycle descriptor]
    C[Ordered execution-role instances]
    X[Exact child Workflow references]
    PC[Parent Workflow plan compilation]

    M --> T
    T --> A
    T --> W
    A --> P
    A --> E
    W --> C
    W --> X
    A --> PC
    W --> PC
```

The compiler maps each execution-role projection completely. It neither compiles nor redefines Mothership Task semantics. Runtime activity never uses the external Task reference or projection identity as a substitute for occurrence or attempt identity.
