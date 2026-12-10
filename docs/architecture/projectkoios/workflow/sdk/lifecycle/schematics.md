# `projectkoios.workflow.sdk.lifecycle` schematic

## Responsibility

```mermaid
flowchart TD
    E{TaskMethodRouteKind}
    P[PURE]
    F[Pure Firer descriptor and binding]
    PF[Deterministic pure firing]
    X[EFFECTFUL]
    D[Effectful method implementation descriptor]
    S[Exact post-authoring selection]
    B[Compiled effectful method binding]
    I[Immutable effectful intent]
    H[Host or owner effect execution]
    O{EffectfulTaskMethodOutcomeKind}
    A[Deterministic outcome admission and replay]
    C[CPN result admission]
    M[Ambiguous: reconciliation required]

    E --> P
    E --> X
    P --> F
    F --> PF
    X --> D
    D --> S
    S --> B
    B --> I
    I -. transferred outside Workflow library .-> H
    H -. correlated immutable outcome .-> O
    O -->|SUCCEEDED or declared terminal failure| A
    O -->|REJECTED or KNOWN_NOT_APPLIED| A
    O -->|AMBIGUOUS| M
    A --> C
```

The dashed host boundary is intentionally outside Workflow execution. Workflow
owns declarations, compilation bindings, immutable correlation values, and
pure replay decisions. It does not perform the effect or automatically repeat
an occurrence whose application status is unknown.
