# `projectkoios.workflow` schematics

## Responsibility

```mermaid
flowchart TD
    MT[Mothership immutable Task]
    ST[SDK Task with CpnFragment and boundaries]
    SW[SDK Workflow specialization]
    K{TaskMethodRouteKind}
    P[PURE]
    E[EFFECTFUL]
    PS[Pure Firer selection]
    ES[Effectful method implementation selection]
    CP[Route-aware Workflow compiler]
    PL[Immutable plan closure]
    CPN[Canonical projectkoios.petrinet.cpn values]
    SN[Restricted projectkoios.petrinet.snakes adapter]
    PI[Pure binding]
    EI[Effectful binding]
    IN[Immutable effectful intent]
    HO[Owner or host effect execution]
    OU[Correlated immutable outcome]
    RP[Deterministic outcome admission and replay]
    CW[Separate child Workflow plan]

    MT --> ST
    ST --> SW
    ST --> K
    K --> P
    K --> E
    P --> PS
    E --> ES
    ST --> CP
    SW --> CP
    PS --> CP
    ES --> CP
    CP --> PL
    CPN --> CP
    PL --> SN
    SN --> RP
    PL --> PI
    PL --> EI
    EI --> IN
    IN --> G{Pristine preparation and direct intent-link append?}
    G -->|no| WAIT[Stop before start]
    G -->|yes| A{Current authorization admitted?}
    A -. yes: host rechecks state and authority .-> HO
    A -->|no| WAIT
    HO -. outcome .-> OU
    OU --> RP
    SW --> CW
```

Workflow schedules from the marking. Hosts own effects, operational scheduling,
and entry checks. The restricted SNAKES adapter remains a candidate under its
existing dependency and production gates. Child Workflows remain separate
compiled boundaries, not a third method route.

```mermaid
flowchart LR
    B[Compiler-produced effectful binding]
    AP[WorkflowEffectfulPlan]
    SK[Shared scheduling kernel]
    SD[Effectful scheduling decision]
    K[Deterministic keys and witnesses]
    H[Append-only generic RunHistory]
    C[Inherited Mothership serialization]
    P[Nominal ports]
    A[Application composition]
    O[Operation owner]

    B --> AP
    AP --> SK
    SK --> SD
    SD --> E[Bounded engine]
    E --> K
    K --> H
    H --> C
    H --> R[Pure retained replay]
    R --> E
    E --> P
    P -. repository, materializer and authorization .-> A
    P -. loader and sole host boundary .-> O
```

The scheduler returns an immutable decision. The engine commits at most one
routing or admitted-success transition per call. Replay validates retained
history by deterministic refiring without owner invocation. Dotted edges denote
interfaces, not installed application or owner adapters.
