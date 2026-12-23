# `_scheduling` schematics

## Responsibility

```mermaid
flowchart LR
    M[Immutable CPN marking]
    D[Compiler-emitted definition]
    I[Exact compiler route inventory]
    X[Complete installed execution profile]
    A[Effectful plan admission]
    K[WorkflowSequentialSchedulingKernel]
    E[Canonical enablement]
    S[Canonical selection]
    O[Closed common observation]
    P[Pure public decision]
    F[Effectful public decision]
    C[Development coordinator]
    R[Retained pure replay]

    X --> A
    A -->|validate complete profile| K
    D --> K
    M --> K
    I --> K
    K --> E
    E -->|success only| S
    E -->|failure| O
    S --> O
    O --> P
    O --> F
    O --> C
    E --> R
    R -. retained directive .-> K
```

Only the kernel imports the canonical enabler and selector. Common failure,
settled, and route classification occurs once. Public wrappers do not advance
the marking, and replay does not create a second selection policy.
