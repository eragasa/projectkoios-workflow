# `DevelopmentRunCoordinator` implementation

## Responsibility

`DevelopmentRunCoordinator` is a final single-writer application service for
one deterministic development CPN. It depends on nominal engine and effect
ports and the existing concrete `WorkflowRuntimeRepository` history boundary.
It does not introduce a development-specific repository abstraction.

For each operation the coordinator:

1. loads and verifies the complete runtime event chain;
2. decodes the latest canonical `DevelopmentRunState` snapshot;
3. validates the exact request, result, firing, marking, and durable-boundary
   route prefix;
4. semantically re-fires the retained history before any pending effect access;
5. reconstructs the canonical CPN definition and current marking;
6. verifies the deterministic native selection against restricted real-SNAKES
   enablement;
7. fires at most one transition;
8. appends one state-bearing runtime event through compare-and-append; and
9. returns without performing another marking mutation.

## Effect ordering

A dispatch transition and an effect result are separate durable boundaries:

```mermaid
sequenceDiagram
    participant C as DevelopmentRunCoordinator
    participant H as WorkflowRuntimeRepository
    participant S as SnakesExecutionEngine
    participant E as DevelopmentEffectPort

    C->>H: load exact history head
    C->>S: fire dispatch binding
    S-->>C: canonical successor marking
    C->>H: append transition event and request
    H-->>C: appended
    C->>E: observe exact request identity
    alt absent externally
        C->>E: dispatch idempotently
    end
    E-->>C: exact result
    C->>H: append result event with unchanged marking
    C->>S: fire later admission binding
    C->>H: append admission transition event
```

External invocation never occurs before the dispatch event is durable. A
result-event append conflict does not authorize blind redispatch: restart uses
`observe` with the original request identity and retains the externally settled
result.

## Closed route policy

The first implementation admits only these effect outcomes:

- implementation attempts one and two: `COMPLETED`;
- technical review attempt one: `CHANGES_REQUIRED`; and
- technical review attempt two: `NO_BLOCKING_FINDINGS`.

Any other correlation or outcome fails closed without changing the marking.
Technical review success advances only to `human_decision_required`; the
coordinator implements no human-decision admission transition.

## Restart and replay

Every appended runtime event retains the complete canonical state for its
boundary. A fresh coordinator can therefore resume after each dispatch firing,
result retention, or admission firing. Before an ordinary operation observes or
dispatches a pending effect, the coordinator semantically re-fires all retained
history and requires exact firing, successor-marking, and head-marking equality.

Explicit replay starts from the retained initial marking and re-fires each ordered firing
record with `SnakesExecutionEngine`. The replayed transition, successor marking,
and final marking must exactly equal retained evidence. Replay never calls
`DevelopmentEffectPort.observe` or `DevelopmentEffectPort.dispatch`.

## Current exclusions

Parallel net writers, production effects, Pi, Git mutation, human-decision
validation, child-run terminal delivery, protected operations, and the larger
development-cycle scenario remain separately gated.
