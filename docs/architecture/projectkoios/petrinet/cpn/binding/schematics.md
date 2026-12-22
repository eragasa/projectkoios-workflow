# `projectkoios.petrinet.cpn.binding` schematics

## Responsibility

```mermaid
flowchart LR
    DEF[CpnDefinition transition variables]
    BIND[CpnBinding]
    STATE[BindingState]
    JSON[Canonical core JSON]
    WF[Workflow BindingKey consumer]

    DEF --> BIND
    BIND --> STATE
    STATE --> JSON
    STATE -. semantic consumption .-> WF
```

Variable order flows unchanged from definition-owned binding through serialized
state. Workflow hashes the canonical state but does not become its owner.
