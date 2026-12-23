# `projectkoios.workflow.execution.effectful` schematics

## Responsibility

This document shows the immutable identity/history boundaries from EEA-1, the
effectful-only plan and scheduling boundaries from EEA-2, and the bounded
replay/engine checkpoint added by EEA-3.

```mermaid
flowchart TD
    PLAN[WorkflowEffectfulPlan]
    MARK[Current CPN marking]
    KERNEL[Shared scheduling kernel]
    SCHED[WorkflowEffectfulScheduler]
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
    REPLAY[WorkflowEffectfulReplay]
    ENGINE[WorkflowEffectfulEngine]
    OWNER[Owner journal and effect]

    PLAN --> KERNEL
    MARK --> KERNEL
    KERNEL --> SCHED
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
    HIST --> REPLAY
    PLAN --> REPLAY
    REPLAY --> ENGINE
    SCHED --> ENGINE
    ENGINE -. prepare and possible start .-> HOST
    HOST --> OWNER
```

`WorkflowEffectfulScheduler` observes but does not fire. EEA-3 replay refires
only retained evidence, while the engine may advance one bounded transition.
`TaskMethodHost` remains the sole possible-entry seam and no concrete owner host
is supplied.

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
