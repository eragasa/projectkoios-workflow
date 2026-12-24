# `WorkflowEffectfulRunResult` implementation

## Responsibility

The frozen dataclass validates a closed field partition for each technical kind.
`SETTLED` requires trusted history and one settlement value. `PROGRESSED`
requires trusted history and either `ROUTING_COMMITTED` or
`EFFECTFUL_SUCCESS_COMMITTED`. `PAUSED` requires an exact linked non-success
outcome identity, reference, and unchanged SDK outcome kind.

Waiting retains one occurrence and a stable reason without claiming an owner
outcome. Preparation and authorization observation fields are permitted only on
waiting variants and only with the expected nominal enum types. Conflict,
indeterminacy, incompatibility, and technical-error variants require compact
failure evidence and prohibit settlement, progress, occurrence, owner-outcome,
preparation, and authorization fields.

```mermaid
classDiagram
    class WorkflowEffectfulRunResult {
      +run_identity
      +kind
      +run_history
      +settlement_kind
      +outcome_kind
      +preparation_disposition
      +start_authorization_admission_kind
      +failure_reference
      +code
    }
    class WorkflowEffectfulRunResultKind
    WorkflowEffectfulRunResult --> WorkflowEffectfulRunResultKind
```
