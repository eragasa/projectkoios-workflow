# `projectkoios.workflow.execution.effectful.ports` schematics

## Responsibility

This schematic shows final validation methods around adapter-owned operations.

```mermaid
flowchart TD
    ENGINE[Future Workflow effectful engine]
    REPO[RunHistoryRepository final methods]
    MAT[InputMaterializer final method]
    HOST[TaskMethodHost final methods]
    LOAD[OwnerRecordLoader final methods]
    APP[Application repository and materializer adapters]
    OWNER[Operation-owner host and journal]

    ENGINE --> REPO
    ENGINE --> MAT
    ENGINE --> HOST
    ENGINE --> LOAD
    REPO --> APP
    MAT --> APP
    HOST --> OWNER
    LOAD --> OWNER
```

```mermaid
sequenceDiagram
    participant W as Workflow
    participant H as TaskMethodHost
    participant O as Owner
    W->>H: prepare(validated intent, authorization reference)
    H->>O: retain intent before possible entry
    O-->>H: retained intent and opaque reference
    H-->>W: exact retained intent
    Note over W,H: generic intent link must commit before start
    W->>H: start(retained intent, authorization reference)
    H->>O: owner-controlled enter or observe
    O-->>H: classified retained outcome
    H-->>W: revalidated exact outcome
```

EEA-1 defines this contract only and performs no sequence execution.
