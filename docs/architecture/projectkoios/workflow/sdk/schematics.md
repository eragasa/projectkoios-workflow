# `projectkoios.workflow.sdk` schematic

## Responsibility

```mermaid
flowchart TD
    subgraph PK[Mothership distribution projectkoios]
        MT[projectkoios.tasks.base.Task]
        BTR[BaseTypedRecord]
        TJSON[Typed canonical JSON]
    end

    subgraph A[Unreleased Workflow SDK]
        CPN[Immutable Task CPN fragments]
        T[SDK Task subclass<br/>mini CPN net and child mapping]
        W[Workflow execution-boundary Task]
        H[Constructor, argument, result,<br/>and error boundaries]
        TC[Named child Task mapping]
        WC[Child Workflow contracts]
        F[Firer nominal ABC<br/>pure Task execution boundary]
    end

    subgraph S[Workflow service]
        CO[Compiler and namespace closure]
        FP[Flat canonical CPN plans]
        RT[Durable runs and occurrences]
        EF[Durable effect lifecycle]
        CH[Child Workflow coordination]
    end

    MT -->|nominal subclass| T
    BTR --> CPN
    BTR --> H
    TJSON --> CPN
    TJSON --> H
    CPN --> T
    H --> T
    T --> W
    TC --> T
    T --> CO
    W --> CO
    CO --> FP
    FP --> RT
    F --> RT
    EF --> RT
    WC --> CH
    CH --> RT
```

The SDK owns immutable authoring and boundary contracts only. Mothership owns canonical Task semantics and typed serialization; Workflow service owns compilation, mutable execution state, effects, persistence, replay, and child-run coordination. No source Task or live CPN engine object is persisted.
