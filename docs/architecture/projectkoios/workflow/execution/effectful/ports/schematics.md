# `projectkoios.workflow.execution.effectful.ports` schematics

## Responsibility

This schematic shows final Workflow validation methods around adapter-owned
operations. Owner preparation and application authorization are separate
evidence sources; neither can mint the other's authority.

```mermaid
flowchart TD
    ENGINE[WorkflowEffectfulEngine]
    REPO[RunHistoryRepository final methods]
    MAT[InputMaterializer final method]
    HOST[TaskMethodHost final methods]
    LOAD[OwnerRecordLoader final methods]
    AUTH[StartAuthorizationAdmitter final method]
    APP[Application adapters and current grants]
    OWNER[Operation-owner host and journal]

    ENGINE --> REPO
    ENGINE --> MAT
    ENGINE --> HOST
    ENGINE --> LOAD
    ENGINE --> AUTH
    REPO --> APP
    MAT --> APP
    AUTH --> APP
    HOST --> OWNER
    LOAD --> OWNER
```

```mermaid
sequenceDiagram
    participant W as Workflow
    participant H as TaskMethodHost
    participant A as StartAuthorizationAdmitter
    participant O as Owner
    W->>H: prepare(validated intent, authorization reference)
    H->>O: retain or observe exact intent
    O-->>H: retained intent plus owner disposition
    H-->>W: TaskMethodPreparationResult
    W->>W: append exact generic intent link
    alt direct APPENDED and newly registered pristine
        W->>A: admit current correlated authorization
        alt ADMITTED
            W->>H: start(retained intent, authorization reference)
            H->>O: owner-controlled entry with owner recheck
        else stale, denied, missing, or indeterminate
            W-->>W: wait with zero public starts
        end
    else duplicate, prior claim, prior entry, prior outcome, or uncertainty
        W-->>W: wait with zero public starts
    end
```

The `AuthorizationReference` remains correlation-only. The application result is
fresh and non-reusable, while the owner still rechecks its own durable state and
authority at actual entry.
