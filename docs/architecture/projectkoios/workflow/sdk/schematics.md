# `projectkoios.workflow.sdk` schematic

## Responsibility

```mermaid
flowchart TD
    subgraph M[Mothership projectkoios]
        MT[projectkoios.tasks.base.Task]
        SR[BaseTypedRecord and canonical typed JSON]
    end

    subgraph SDK[Workflow SDK library]
        T[SDK Task]
        W[Workflow specialization]
        C[CpnFragment and composition]
        B[Constructor and method boundaries]
        K{TaskMethodRouteKind}
        P[PURE: Firer contracts]
        E[EFFECTFUL: descriptor, intent, outcome contracts]
        CH[Child Workflow boundary records]
    end

    subgraph COMP[Workflow compilation library]
        PC[Exhaustive route-aware compiler]
        PL[Immutable plan closure]
    end

    subgraph HOST[Owner or host responsibility]
        EX[Effect execution]
        ST[Storage and scheduling]
        AU[Authority and operational recovery]
    end

    MT --> T
    SR --> T
    SR --> C
    SR --> B
    T --> W
    C --> T
    B --> T
    B --> K
    K --> P
    K --> E
    T --> PC
    W --> PC
    P --> PC
    E --> PC
    PC --> PL
    CH --> PL
    E -. immutable intents and outcomes .-> HOST
    EX --> HOST
    ST --> HOST
    AU --> HOST
```

Workflow library code owns contracts, compilation, correlation, and
deterministic replay decisions. The host boundary owns actual effects and does
not become part of immutable Task authoring identity.
