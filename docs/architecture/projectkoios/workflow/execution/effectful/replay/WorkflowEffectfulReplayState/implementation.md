# `WorkflowEffectfulReplayState` implementation

## Responsibility

The frozen dataclass validates non-negative revision and count values and exact
pending-chain relationships. It also validates that the reconstructed marking
identifier belongs to the supplied run and that every pending identity belongs
to the same occurrence and attempt chain established by replay.

The engine consumes this state to schedule the next observation. If settlement
is present, the engine returns it. If a retained intent lacks an outcome, the
engine returns waiting rather than redispatching. If a retained successful
outcome lacks generic success commitment, the engine may refire and append that
commit without owner entry.

```mermaid
classDiagram
    class WorkflowEffectfulReplayState {
      +marking_state
      +revision
      +committed_transition_count
      +next_occurrence_ordinal
      +pending_occurrence
      +retained_intent
      +retained_outcome
      +settlement_kind
    }
```
