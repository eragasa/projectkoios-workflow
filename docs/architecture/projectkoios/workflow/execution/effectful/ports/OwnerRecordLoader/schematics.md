# `OwnerRecordLoader` schematics

## Responsibility

```mermaid
flowchart LR
    W[Workflow restart or replay]
    REF[OwnerReference]
    L[OwnerRecordLoader final method]
    J[Owner journal]
    REC[RetainedIntent or RetainedOutcome]

    W --> REF
    REF --> L
    L -. query-only load .-> J
    J --> REC
    REC --> L
    L --> W
```

No arrow represents owner invocation or reconciliation. A reference mismatch
fails before the record is admitted to generic history validation.
