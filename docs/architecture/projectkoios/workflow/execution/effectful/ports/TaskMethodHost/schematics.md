# `TaskMethodHost` schematics

## Responsibility

```mermaid
sequenceDiagram
    participant W as Workflow
    participant H as TaskMethodHost
    participant J as Owner journal
    participant E as Owner effect boundary

    W->>H: prepare(intent, authorization reference)
    H->>J: retain or observe exact intent
    J-->>H: retained intent plus durable disposition
    H-->>W: TaskMethodPreparationResult
    Note over W: append generic intent link and evaluate separate application admission
    W->>H: start(retained intent, authorization reference)
    H->>E: recheck owner state and authority, then enter at most once or observe
    E->>J: retain classified outcome and evidence
    J-->>H: RetainedOutcome
    H-->>W: validated retained outcome
```

The retained intent's binding is checked before the `start` adapter hook. The
preparation disposition and application admission are necessary Workflow-side
fences but cannot substitute for the owner's entry-time checks.
