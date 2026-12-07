# `projectkoios.workflow.cpn` schematics

## Responsibility

```mermaid
flowchart LR
    F[Workflow fragment definitions]
    C[projectkoios.workflow.cpn.composition]
    D[projectkoios.petrinet.cpn<br/>canonical definition and marking]
    S[projectkoios.petrinet.snakes<br/>restricted SNAKES adapter]
    W[Workflow coordinator]
    R[Durable Workflow repository]

    F --> C
    C --> D
    W --> D
    W --> S
    D --> S
    S --> W
    W --> R
```

For external work, a committed dispatch firing creates a durable effect request. The effect runs outside the Petri-net backend, and a later admission firing consumes the retained result.

```mermaid
sequenceDiagram
    participant W as Workflow coordinator
    participant B as Selected Petri-net backend
    participant R as Durable repository
    participant E as External effect adapter

    W->>B: fire dispatch transition
    B-->>W: canonical successor with effect request
    W->>R: commit firing and request
    W->>E: dispatch retained effect identity
    E-->>W: settled result
    W->>R: retain result idempotently
    W->>B: fire result-admission transition
    B-->>W: canonical routed successor
    W->>R: commit admission firing
```

Replay re-admits retained results and never repeats completed effects.
