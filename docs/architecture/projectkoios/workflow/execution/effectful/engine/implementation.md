# Effectful engine implementation

## Responsibility

`src/python/projectkoios/workflow/execution/effectful/engine.py` implements the
EEA-3 live ordering fence. A call loads a bounded complete `RunHistory`, invokes
`WorkflowEffectfulReplay`, schedules the reconstructed marking, and commits at
most one routing or effectful-success transition before returning.

The engine derives one occurrence from the selected binding and marking,
materializes inputs before attempt identity production, commits the request,
constructs the SDK intent, and calls `TaskMethodHost.prepare`. Only a direct
`APPENDED` acknowledgement for `EFFECTFUL_INTENT_LINKED` grants the same call
permission to reach `start`. `IDEMPOTENT` and exact readback establish retention
but return waiting because they do not identify which coordinator created the
fence. A call that begins with an existing intent link also returns waiting and
never reinvokes the host. Linked success is re-admitted and deterministically
refired without owner entry.

Repository conflict and indeterminacy remain technical result kinds. Exact
readback may prove only that the proposed event is the retained head; a later
neighbor is not accepted from stale replay state. No repository error is
converted into an owner outcome.

```mermaid
flowchart TD
    LOAD[Load complete history] --> REPLAY[Pure effectful replay]
    REPLAY --> SCHEDULE[EEA-2 scheduler]
    SCHEDULE -->|routing| FIRE[Canonical CPN firer]
    SCHEDULE -->|effectful| PREPARE[Host prepare]
    PREPARE --> LINK[Commit intent link]
    LINK --> START[Single possible host start]
    START --> OUTCOME[Commit outcome link]
    OUTCOME -->|succeeded| FIRE
    OUTCOME -->|non-success| PAUSE[Paused exact owner outcome]
    FIRE --> COMMIT[Commit successor marking]
```
