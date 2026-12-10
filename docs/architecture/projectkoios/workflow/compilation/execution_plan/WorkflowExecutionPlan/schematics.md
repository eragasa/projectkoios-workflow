# `WorkflowExecutionPlan` schematic

## Responsibility

```mermaid
flowchart TD
    W[Workflow content identity]
    C[Canonical flat parent CPN]
    P[Pure method bindings]
    E[Effectful method bindings]
    N[Separate child Workflow plan references]
    R[Retained payload bindings]
    X[Execution profile and compiler evidence]
    EP[Complete WorkflowExecutionPlan]

    W --> EP
    C --> EP
    P --> EP
    E --> EP
    N --> EP
    R --> EP
    X --> EP

    E -. later constructs .-> I[Effectful method intent]
    I -. host-owned execution outside plan .-> O[Correlated outcome]
```

The plan closes semantics but performs no execution. Pure and effectful method
bindings are structurally separate, while child Workflows remain separate plans
rather than method-route variants.
