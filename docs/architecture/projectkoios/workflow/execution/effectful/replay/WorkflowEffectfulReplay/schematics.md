# `WorkflowEffectfulReplay` schematics

## Responsibility

The replay service reconstructs the same semantic checkpoints from retained
values and rejects any divergence.

```mermaid
flowchart LR
    M0[Initial marking] --> D0[Scheduler decision]
    D0 --> E[Next retained event]
    E --> V[Event-specific validation]
    V --> M1[Reconstructed marking or pending state]
    M1 --> D1[Next scheduler decision]
    D1 --> E2[Next retained event]
    E2 --> V2[Repeat validation]
```

Generic event bodies contain identities and references only. Owner payload
bodies remain outside the replay state and are inspected solely through the
owner-controlled retained record boundary.
