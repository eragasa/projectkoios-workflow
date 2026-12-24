# `projectkoios.workflow.execution.effectful` schematics

## Responsibility

This document shows immutable runtime identity and history, exact compiler-plan
coverage, the EEA-4 pre-start fence, and owner-free retained-outcome admission.

```mermaid
flowchart TD
    PLAN[WorkflowEffectfulPlan]
    MARK[Current CPN marking]
    SCHED[Shared scheduling kernel]
    RUN[Workflow run identity]
    OCC[Occurrence identity]
    COM[RequestCommitment]
    ATT[Attempt identity]
    HIST[RunHistory]
    REPO[RunHistoryRepository]
    PREP[TaskMethodHost prepare]
    DISP[Preparation disposition]
    AUTH[StartAuthorizationAdmitter]
    START[TaskMethodHost start]
    ADMIT[WorkflowEffectfulOutcomeAdmission]
    OWNER[Owner journal and effect]

    PLAN --> SCHED
    MARK --> SCHED
    RUN --> OCC
    OCC --> COM
    COM --> ATT
    OCC --> HIST
    ATT --> HIST
    HIST -. compare-and-append .-> REPO
    PREP --> DISP
    DISP --> AUTH
    AUTH --> START
    START --> OWNER
    OWNER -. already retained evidence .-> ADMIT
    PLAN --> ADMIT
    HIST --> ADMIT
    ADMIT --> REPO
```

The arrows from preparation through authorization to start are conditional. The
engine continues only for direct intent-link `APPENDED`, owner disposition
`NEWLY_REGISTERED_PRISTINE`, and current application result `ADMITTED`.
`AuthorizationReference` remains correlation-only, and owner entry still owns
its final durable-state and authority checks.

```mermaid
stateDiagram-v2
    [*] --> Admitted
    Admitted --> RoutingCommitted
    RoutingCommitted --> RoutingCommitted
    Admitted --> OccurrenceSelected
    RoutingCommitted --> OccurrenceSelected
    OccurrenceSelected --> IntentLinked
    IntentLinked --> Waiting: duplicate, prior claim or entry, stale grant, uncertainty, restart
    IntentLinked --> OutcomeLinked: one freshly fenced public start or admitted external evidence
    OutcomeLinked --> IntentLinked: separately authorized non-success attempt
    OutcomeLinked --> SuccessCommitted: SUCCEEDED only
    SuccessCommitted --> RoutingCommitted
    SuccessCommitted --> OccurrenceSelected
    Admitted --> Settled
    RoutingCommitted --> Settled
    SuccessCommitted --> Settled
    Settled --> [*]
```

The state diagram describes representable generic history, not permission to
invoke an owner or create another attempt. Separate owner and application
policies govern those actions.
