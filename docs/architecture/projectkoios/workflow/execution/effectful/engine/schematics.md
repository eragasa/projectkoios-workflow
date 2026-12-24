# Effectful engine schematics

## Responsibility

This schematic records the durable pre-start ordering. Generic Workflow history,
application grants, and the owner journal remain separate authorities; no
transaction is claimed across them.

```mermaid
sequenceDiagram
    participant E as WorkflowEffectfulEngine
    participant R as RunHistoryRepository
    participant H as TaskMethodHost
    participant A as StartAuthorizationAdmitter
    participant O as Operation owner
    E->>R: load complete verified prefix
    E->>E: replay and schedule marking
    E->>R: append occurrence selected
    E->>H: prepare exact SDK intent
    H-->>E: retained intent plus owner disposition
    E->>R: append exact intent link
    R-->>E: direct APPENDED or non-new retention
    alt direct APPENDED and NEWLY_REGISTERED_PRISTINE
        E->>A: evaluate current correlated authorization
        alt ADMITTED
            E->>H: start retained intent once
            H->>O: entry-time owner state and authority recheck
            H-->>E: exact retained owner outcome
            E->>R: append complete outcome-link event
        else NOT_ADMITTED_OR_STALE or INDETERMINATE
            E-->>E: wait with zero public starts
        end
    else non-pristine preparation or non-new link
        E-->>E: wait with zero public starts
    end
```

A restart at a committed intent link performs retained-record loading only. It
cannot infer owner non-entry and cannot reuse prior owner or application
evidence to call `start`.

```mermaid
sequenceDiagram
    participant B as Bootstrap or owner integration
    participant V as WorkflowEffectfulOutcomeAdmission
    participant R as RunHistoryRepository
    B->>V: validate exact retained outcome evidence
    V->>V: pure plan, binding, intent, and SDK validation
    V->>R: append complete EFFECTFUL_OUTCOME_LINKED event
    alt APPENDED
        R-->>V: direct retained event
    else IDEMPOTENT, CONFLICT, or INDETERMINATE
        V->>R: bounded exact readback
        R-->>V: trust only proposal as current head
    end
```

The second sequence does not discover owner state or call an owner. It admits
only evidence already supplied by the separately authorized integration.
