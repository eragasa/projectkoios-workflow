# `WorkflowEngine` schematic

## Responsibility

```mermaid
flowchart TD
    P[WorkflowExecutionPlan]
    S[Selected CPN binding and immutable runtime state]
    E[WorkflowEngine]
    K{TaskMethodRouteKind}
    PB[Pure method binding]
    PF[Exact pure Firer result]
    EB[Effectful method binding]
    EI[EffectfulTaskMethodIntent]
    EH[Owner-controlled host]
    EO{EffectfulTaskMethodOutcomeKind}
    CW[Separate child Workflow plan and run]
    CD[Admitted terminal child delivery]
    A[Task result admission]
    F[CpnTransitionFirer]
    N[Immutable successor state and replay evidence]
    M[Ambiguous: reconciliation required]

    P --> E
    S --> E
    E --> K
    K -->|PURE| PB
    PB --> PF
    PF --> A
    K -->|EFFECTFUL| EB
    EB --> EI
    EI -. outside Workflow library .-> EH
    EH -. correlated outcome .-> EO
    EO -->|SUCCEEDED| A
    EO -->|AMBIGUOUS| M
    EO -->|other closed outcome| N
    CW --> CD
    CD --> A
    A --> F
    F --> N
```

The engine coordinates immutable semantics only. Effect execution and storage
remain outside the library, while child Workflows remain separate boundaries.
