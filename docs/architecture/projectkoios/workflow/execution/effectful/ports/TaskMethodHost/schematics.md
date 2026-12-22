# `TaskMethodHost` schematics

## Responsibility

```mermaid
sequenceDiagram
    participant W as Workflow
    participant H as TaskMethodHost
    participant J as Owner journal
    participant E as Owner effect boundary

    W->>H: prepare(intent, authorization reference)
    H->>J: retain exact intent
    J-->>H: owner reference
    H-->>W: RetainedIntent
    Note over W: append generic intent link
    W->>H: start(retained intent, authorization reference)
    H->>E: enter at most once or observe
    E->>J: retain classified outcome and evidence
    J-->>H: RetainedOutcome
    H-->>W: validated retained outcome
```

The retained intent's binding is checked before the `start` adapter hook. A
post-return validator cannot substitute for that pre-entry fence.
