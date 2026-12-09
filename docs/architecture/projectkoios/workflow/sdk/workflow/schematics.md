# `projectkoios.workflow.sdk.workflow` schematics

## Responsibility

```mermaid
flowchart TD
    T[SDK Task mini CPN]
    W[Workflow specialization]
    M[Method boundaries: PURE or EFFECTFUL]
    C[Parent-local child Task mapping]
    X[Explicit connections and exports]
    CP[Route-aware Workflow compiler]
    FP[Flat WorkflowExecutionPlan]
    CB[Separate child Workflow plan bindings]
    H[Optional consuming host]

    T --> W
    M --> W
    C --> W
    X --> W
    W --> CP
    CP --> FP
    CP --> CB
    FP -. immutable plan .-> H
    CB -. separate child correlation .-> H
```

Workflow is a compilation boundary, not an execution service and not another method-route enum value.
