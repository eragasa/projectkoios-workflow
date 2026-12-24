# `WorkflowEffectfulOutcomeAdmission` schematics

## Responsibility

```mermaid
flowchart TD
    PLAN[Admitted exact plan]
    HIST[Pending-intent RunHistory]
    BIND[Compiler-owned binding object]
    INTENT[Exact RetainedIntent]
    OUTCOME[Exact RetainedOutcome]
    VALIDATE[Pure correlation validation]
    EVENT[Complete HistoryEvent]
    REPO[RunHistoryRepository]
    READBACK[Exact-head readback]

    PLAN --> VALIDATE
    HIST --> VALIDATE
    BIND --> VALIDATE
    INTENT --> VALIDATE
    OUTCOME --> VALIDATE
    VALIDATE --> EVENT
    EVENT --> REPO
    REPO --> READBACK
```

The service receives evidence; it does not discover it. Generic history retains
only compact identities, the owner outcome reference, and the closed outcome
kind. Owner payload bodies and owner journals remain outside Workflow history.
