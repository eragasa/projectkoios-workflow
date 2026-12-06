# `projectkoios` namespace schematics

## Responsibility

```mermaid
flowchart LR
    B[Base and serialization contracts]
    subgraph P[projectkoios.petrinet]
        C[cpn<br/>canonical model]
        S[snakes<br/>restricted adapter]
    end
    W[projectkoios.workflow<br/>durable orchestration]
    I[Ingestion owners]
    Q[Simulation owners]
    A[Application owners]
    X[projectkoios-snakes]

    B --> C
    C --> S
    X --> S
    C --> W
    S --> W
    W -. stable SDK contracts .-> I
    W -. stable SDK contracts .-> Q
    W -. stable SDK contracts .-> A
```

```mermaid
flowchart TD
    D[Owner and Workflow definitions]
    C[Canonical CPN values]
    E[Selected Petri-net backend]
    R[Workflow run and marking revisions]
    F[External effects]
    H[Retained history and replay]

    D --> C
    C --> E
    E --> R
    R --> F
    F --> R
    R --> H
```

Petri-net packages supply canonical semantics and bounded execution. Workflow remains the durable control plane.
