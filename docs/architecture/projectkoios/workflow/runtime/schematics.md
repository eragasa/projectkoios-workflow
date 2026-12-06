# `projectkoios.workflow.runtime` schematics

> **Status: provisional architecture iteration 2.**

## Responsibility

```mermaid
flowchart TD
    R[Parent Workflow run]
    S[Selected Task instance and CPN binding]
    Oc[Occurrence and attempt]
    K{Task execution kind}
    P[Pure Firer route]
    E[Effect lifecycle route]
    W[Workflow-backed route]
    I[Durably retained child intent]
    Pm[Orchestration-only permit]
    Cr[Prepared creation or reconciliation record]
    Ds[Durably retained exact dispatch]
    Cp[Configured nominal child creator]
    C[Distinct actual child Workflow run]
    Ro[Configured authoritative registry observer]
    Ob[Immutable creator or registry evidence]
    Rel[Explicit child-role to runtime relation]
    D[Admitted child terminal delivery]
    A[Admitted Task result]
    F[Pure parent CPN firing]
    M[Atomic successor marking and history]

    R --> S
    S --> Oc
    Oc --> K
    K --> P
    K --> E
    K --> W
    W --> I
    I --> Pm
    Pm --> Cr
    Cr --> Ds
    Ds --> Cp
    Cp -. external creation outcome .-> C
    Ds --> Ro
    C -. exact registry observation .-> Ro
    Cp --> Ob
    Ro --> Ob
    Ob --> Rel
    Rel -. later lifecycle reconstruction .-> D
    P --> A
    E --> A
    D --> A
    A --> F
    F --> M
    M --> R
```

Long-running effects and child execution never hold a database transaction.
The implemented workflow-backed Task route retains an exact dispatch before invoking a
configured creator port. Once that dispatch exists, missing or ambiguous
evidence cannot trigger another creator call; reconciliation uses only the
configured read-only registry observer against the original target. Successful
structural evidence explicitly maps dedicated child-role identities to actual
runtime identities.

Workflow does not yet supply a production owner creator or registry adapter. Child lifecycle and terminal delivery remain later work. Exact reservations and compare-and-swap protect parent firing. Parent and child commits remain separate. Rejected, failed, ambiguous, cancelled, uncontained, or unadmitted child outcomes cannot fabricate a successful Task result or domain transition.

The iterative development specialization reuses the same generic occurrence and effect boundaries:

```mermaid
flowchart LR
    MT[Mothership Task reference]
    O[Development phase occurrence]
    N[Restricted SNAKES development net]
    D[Durably committed dispatch]
    X[External architecture, implementation, or review effect]
    R[Retained result]
    A[Result-admission firing]
    Q[Next phase, rework loop, or terminal marking]

    MT --> O
    O --> N
    N --> D
    D --> X
    X --> R
    R --> A
    A --> Q
    Q --> N
```

See the complete [development class, control-flow, and effect data-flow diagrams](development/schematics.md).
