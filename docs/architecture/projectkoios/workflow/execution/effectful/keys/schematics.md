# `projectkoios.workflow.execution.effectful.keys` schematics

## Responsibility

This schematic records the versioned semantic preimages used by EEA-1.

```mermaid
flowchart LR
    RUN[WorkflowRunIdentity] --> HK[HistoryKey]
    BS[BindingState] --> BK[BindingKey]
    RUN --> OCC[WorkflowOccurrenceIdentity]
    PLAN[Plan identity] --> OCC
    CPN[CPN identity and marking position] --> OCC
    BK --> OCC
    AUTH[AuthorizationReference] --> COM[RequestCommitment]
    WIT[Ordered InputWitness tuple] --> COM
    OCC --> COM
    COM --> ATT[WorkflowAttemptIdentity]
    OCC --> ATT
    HK --> EK[EventKey]
    PREV[Predecessor and sequence] --> EK
    BODY[Canonical event body] --> EK
```

The commitment-to-attempt edge is acyclic because witnesses and authorization
are committed before the SDK intent includes the derived attempt identity.
Opaque references remain correlation values rather than authority or evidence
bodies.
