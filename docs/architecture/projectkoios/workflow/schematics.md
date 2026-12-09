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
    IN -. outside Workflow library .-> HO
    HO -. outcome .-> OU
    OU --> RP
    SW --> CW
```

The library closes semantics and deterministic transitions. The selected restricted SNAKES adapter remains the candidate CPN firing engine under its existing dependency and production gates. Hosts own actual effects, storage, scheduling, and authority. Child Workflows remain separate compiled boundaries and are not represented as a third method-route enum value.
