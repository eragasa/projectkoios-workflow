# `projectkoios.workflow.sdk.cpn` schematics

## Responsibility

The schematic distinguishes portable Task fragment authoring from canonical service-side CPN execution.

```mermaid
flowchart TD
    T[Mothership Task semantics]
    SF[SDK Task mini-net fragment]
    EH[Constructor and method boundaries]
    CT[Child Task fragment occurrences]
    WC[Workflow composition]
    CO[Compiler validation and namespace closure]
    FD[Flat canonical CPN definition]
    MK[Durable marking revisions]
    BE[Restricted execution backend]

    T --> SF
    EH --> SF
    SF --> CT
    CT --> WC
    WC --> CO
    CO --> FD
    FD --> MK
    MK --> BE
```

SDK fragments contain immutable semantics and public ports only. Runtime markings and backend objects never flow back into Task source definitions.
