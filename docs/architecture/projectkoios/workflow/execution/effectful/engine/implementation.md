# Effectful engine implementation

## Responsibility

`src/python/projectkoios/workflow/execution/effectful/engine.py` implements the
bounded live ordering fence and public generic-history outcome admission. A live
call loads a complete `RunHistory`, invokes `WorkflowEffectfulReplay`, schedules
the reconstructed marking, and commits at most one routing or effectful-success
transition before returning.

The engine derives one occurrence from the selected binding and marking,
materializes inputs before attempt identity production, commits the request,
constructs the SDK intent, and calls `TaskMethodHost.prepare`. Preparation now
returns the exact retained intent and a closed owner disposition. The engine
appends the generic intent link for every valid preparation result, but proceeds
toward public start only for a direct `APPENDED` acknowledgement combined with
`NEWLY_REGISTERED_PRISTINE`.

Immediately before `TaskMethodHost.start`, the engine calls
`StartAuthorizationAdmitter.admit` with the exact run, compiler-owned binding,
occurrence, attempt, retained intent, owner reference, and
`AuthorizationReference`. Only `ADMITTED` continues. `NOT_ADMITTED_OR_STALE`,
`INDETERMINATE`, adapter exceptions, and any substituted result fail closed.
Existing or exact-readback intent linkage never calls the authorization adapter
and never enters the owner.

`_HistoryEventAppender` centralizes complete `HistoryEvent` construction,
compare-and-append, and exact-head readback. It rejects an already exhausted
history prefix before repository mutation. Direct statuses remain observable.
Readback trusts only the proposed event as the current retained head; a later
neighbor is not accepted from stale replay state. Repository conflict and
indeterminacy remain technical result families and are never converted to owner
outcomes.

`WorkflowEffectfulOutcomeAdmission.validate` is I/O-free. It requires an exact
plan-owned binding, the pending intent as the retained history head, exact owner
intent readback correlation, and pure SDK outcome validation. `admit` then
constructs and appends the complete `EFFECTFUL_OUTCOME_LINKED` event through the
shared appender. All five SDK owner outcomes are preserved. The service neither
loads owner records nor invokes `prepare`, `start`, reconciliation, cancellation,
or any provider operation.

```mermaid
flowchart TD
    LOAD[Load complete history] --> REPLAY[Pure effectful replay]
    REPLAY --> SCHEDULE[EEA-2 scheduler]
    SCHEDULE -->|routing| FIRE[Canonical CPN firer]
    SCHEDULE -->|effectful| PREPARE[Host prepare plus owner disposition]
    PREPARE --> LINK[Commit intent link]
    LINK --> PRISTINE{Newly registered pristine?}
    PRISTINE -->|no| WAIT[Wait with zero starts]
    PRISTINE -->|yes| AUTH[Evaluate current authorization]
    AUTH -->|not admitted or indeterminate| WAIT
    AUTH -->|admitted| START[Single possible host start]
    START --> OUTCOME[Commit outcome link]
    OUTCOME -->|succeeded| FIRE
    OUTCOME -->|non-success| PAUSE[Paused exact owner outcome]
    FIRE --> COMMIT[Commit successor marking]
```
