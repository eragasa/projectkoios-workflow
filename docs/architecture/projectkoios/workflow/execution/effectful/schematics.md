# `projectkoios.workflow.execution.effectful` schematics

## Responsibility

This document shows the immutable authority and data boundaries implemented by
EEA-1.

```mermaid
flowchart TD
    RUN[Workflow run identity]
    HK[HistoryKey]
    BS[Canonical BindingState]
    BK[BindingKey]
    OCC[Occurrence identity]
    MAT[InputMaterializer port]
    WIT[Ordered InputWitness tuple]
    COM[RequestCommitment]
    ATT[Attempt identity]
    HIST[RunHistory]
    REPO[RunHistoryRepository port]
    HOST[TaskMethodHost port]
    OWNER[Owner journal and effect]

    RUN --> HK
    BS --> BK
    RUN --> OCC
    BK --> OCC
    MAT --> WIT
    OCC --> COM
    WIT --> COM
    COM --> ATT
    HK --> HIST
    OCC --> HIST
    ATT --> HIST
    HIST -. load and compare-and-append .-> REPO
    HIST -. compact intent/outcome references .-> HOST
    HOST --> OWNER
```

`TaskMethodHost` is the sole possible-entry seam, but EEA-1 only defines and validates
the port. No concrete host is supplied.

```mermaid
stateDiagram-v2
    [*] --> Admitted
    Admitted --> RoutingCommitted
    RoutingCommitted --> RoutingCommitted
    Admitted --> OccurrenceSelected
    RoutingCommitted --> OccurrenceSelected
    OccurrenceSelected --> IntentLinked
    IntentLinked --> OutcomeLinked
    OutcomeLinked --> IntentLinked: separately authorized non-success attempt
    OutcomeLinked --> SuccessCommitted: SUCCEEDED only
    SuccessCommitted --> RoutingCommitted
    SuccessCommitted --> OccurrenceSelected
    Admitted --> Settled
    RoutingCommitted --> Settled
    SuccessCommitted --> Settled
    Settled --> [*]
```

At the exact committed transition limit, only settlement may follow. History
cannot represent additional selected work after exhaustion.
