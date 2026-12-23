# `WorkflowEffectfulReplay` implementation

## Responsibility

The replay service first validates the admitted event against the plan closure,
initial marking, repository authority, terminal places, and transition limit.
For each later event it repeats the EEA-2 scheduler observation from the current
marking before validating the event-specific body.

Routing requires an exact routing decision and deterministic firer result.
Occurrence selection must match the selected effectful binding and derived
occurrence identity. Intent and outcome links require exact owner references and
plan-bound SDK record reconstruction. Successful admission requires
`SUCCEEDED`, a literal versioned admission identity preimage, and deterministic
firing evidence.

```mermaid
stateDiagram-v2
    [*] --> Admitted
    Admitted --> Admitted: routing committed
    Admitted --> PendingOccurrence: occurrence selected
    PendingOccurrence --> PendingIntent: intent linked
    PendingIntent --> PendingOutcome: outcome linked
    PendingOutcome --> Admitted: success committed
    PendingOutcome --> PendingOutcome: non-success pause
    Admitted --> Settled: settlement event
```

Malformed ordering is rejected rather than repaired.
