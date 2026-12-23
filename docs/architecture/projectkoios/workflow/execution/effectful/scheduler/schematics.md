# `effectful.scheduler` schematics

## Responsibility

```mermaid
flowchart TD
    P[WorkflowEffectfulPlan]
    M[Current CPN marking]
    K[Shared scheduling kernel]
    X{Selection outcome}
    S[Settled decision]
    R[Routing decision]
    T[Effectful Task decision]
    F[Scheduling failure]

    P --> K
    M --> K
    K --> X
    X -->|empty| S
    X -->|selected, unbound| R
    X -->|selected, indexed| T
    X -->|failed or invalid| F
```

Every edge is observational. No branch fires the CPN or enters an owner host.
