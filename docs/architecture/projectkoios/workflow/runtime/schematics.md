# `projectkoios.workflow.runtime` schematics

## Responsibility

```mermaid
flowchart TD
    P[Exact WorkflowExecutionPlan]
    S[Selected CPN binding and immutable state]
    K{TaskMethodRouteKind}
    PR[Pure method binding]
    PF[Validated pure Firer result]
    ER[Effectful method binding]
    EI[Immutable effectful intent]
    EH[Owner-controlled host]
    EO{EffectfulTaskMethodOutcomeKind}
    CA[CPN result admission]
    CF[Deterministic CPN firing]
    NS[Immutable successor state and evidence]
    CW[Separate child Workflow boundary]
    CD[Exact terminal child delivery]
    AM[Ambiguous: reconciliation required]

    P --> S
    S --> K
    K -->|PURE| PR
    PR --> PF
    PF --> CA
    K -->|EFFECTFUL| ER
    ER --> EI
    EI -. outside Workflow library .-> EH
    EH -. correlated outcome .-> EO
    EO -->|SUCCEEDED| CA
    EO -->|declared non-success| NS
    EO -->|AMBIGUOUS| AM
    CW --> CD
    CD --> CA
    CA --> CF
    CF --> NS
```

The reusable runtime computes declarations and deterministic transitions.
Effect execution and persistence remain host responsibilities, and replay never
repeats a completed or ambiguous external effect.
