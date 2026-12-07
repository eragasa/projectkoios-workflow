# `AbstractTask` schematic

## Responsibility

```mermaid
flowchart TD
    M[Mothership Task revision reference]
    T[AbstractTask legacy name<br/>nominal execution role]
    A[Atomic execution role]
    W[Workflow composite execution role]
    P[Pure Firer descriptor]
    E[Effect lifecycle descriptor]
    C[Ordered execution-role instances]
    TD[Immutable TaskDefinition]
    WD[Immutable WorkflowDefinition]

    M --> T
    T --> A
    T --> W
    A --> P
    A --> E
    W --> C
    A --> TD
    W --> WD
    WD --> TD
```

Exactly one execution specialization shape is admitted. Route and composition declarations control compilation and linking but never redefine Mothership Task semantics or replace CPN enablement, selection, or firing semantics.
