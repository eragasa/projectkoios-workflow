# `projectkoios.workflow.execution.effectful.history` schematics

## Responsibility

This schematic shows the predecessor-linked event stream and the compact state
reconstructed during validation.

```mermaid
flowchart TD
    A[RUN_ADMITTED]
    R[ROUTING_COMMITTED]
    O[EFFECTFUL_OCCURRENCE_SELECTED]
    I[EFFECTFUL_INTENT_LINKED]
    U[EFFECTFUL_OUTCOME_LINKED]
    S[EFFECTFUL_SUCCESS_COMMITTED]
    T[RUN_SETTLED]

    A --> R
    R --> R
    A --> O
    R --> O
    S --> O
    O --> I
    I --> U
    U --> I
    U --> S
    S --> R
    A --> T
    R --> T
    S --> T
```

```mermaid
flowchart LR
    EVENTS[Ordered events] --> FOLD[Pure semantic fold]
    FOLD --> MARK[Current marking identity and revision]
    FOLD --> COUNT[Committed transition count]
    FOLD --> PENDING[Pending occurrence, intent, and outcome]
    FOLD --> ORD[Occurrence and attempt ordinals]
```

The fold rejects branching predecessors, noncontiguous sequence, identity
substitution, post-limit work, and settlement over pending owner work.
