# `WorkflowEffectfulReplayState` schematics

## Responsibility

The state represents one validated generic prefix and at most one pending owner
chain under sequential scheduling.

```mermaid
flowchart TD
    S[Replay state] --> M[Current CPN marking]
    S --> R[Revision and transition count]
    S --> O[Optional occurrence]
    O --> I[Optional retained intent]
    I --> U[Optional retained outcome]
    S --> T[Optional settlement]
    T -. excludes .-> O
```

The state is discarded and reconstructed from durable evidence on each engine
call, which prevents an unverified cache from becoming scheduling truth.
