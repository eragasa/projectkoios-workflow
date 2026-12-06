# `projectkoios.petrinet` schematics

## Responsibility

The dependency arrows point from a provider package to its consumer.

```mermaid
flowchart LR
    C[projectkoios.petrinet.cpn<br/>canonical closed CPN model]
    A[projectkoios.petrinet.snakes<br/>restricted adapter]
    S[projectkoios-snakes<br/>snakes.nets.PetriNet]
    W[projectkoios.workflow<br/>durable control plane]

    C --> A
    S --> A
    C --> W
    A --> W
```

The adapter imports canonical CPN values and the external SNAKES API. Workflow consumes canonical values and the adapter while remaining the durable authority. Runtime request/result data may travel in both directions during a call, but that data flow does not reverse the package dependency direction.

```mermaid
sequenceDiagram
    participant W as projectkoios.workflow
    participant A as projectkoios.petrinet.snakes
    participant C as projectkoios.petrinet.cpn validators
    participant S as projectkoios-snakes

    W->>A: canonical definition, marking, and selected binding
    A->>C: validate canonical inputs
    A->>S: construct and operate ephemeral PetriNet
    S-->>A: modes or successor marking
    A->>C: validate canonical projection
    A-->>W: canonical result
```
