# `projectkoios.workflow.sdk.workflow` schematics

## Responsibility

The schematic shows Workflow as a Task execution boundary and separates authoring from runtime execution.

```mermaid
flowchart TD
    T[SDK Task mini-net]
    W[Workflow subclass]
    CD[Inherited named child Task mapping]
    CM[Explicit input, connection, and exit mappings]
    CP[Workflow compiler]
    FP[Flat parent CPN execution plan]
    CB[Child Workflow plan bindings]
    RR[Durable parent and child runs]

    T --> W
    CD --> W
    CM --> W
    W --> CP
    CP --> FP
    CP --> CB
    FP --> RR
    CB --> RR
```

The source Workflow remains immutable and non-executable. Durable run state is created only after the exact compiled plan is admitted by Workflow service.
