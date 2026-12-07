# `projectkoios.workflow.cpn` implementation

## Responsibility

Compile Workflow-owned fragments into canonical `projectkoios.petrinet.cpn` definitions, then invoke one explicitly configured execution backend. The first experimental backend is `projectkoios.petrinet.snakes`; the native implementation remains a conformance oracle during migration.

```mermaid
flowchart TD
    F[Workflow fragments and provenance]
    C[Workflow CPN composer]
    D[projectkoios.petrinet.cpn definition]
    M[Canonical marking]
    B{Configured backend}
    S[projectkoios.petrinet.snakes]
    O[Native conformance oracle]
    R[Canonical binding and successor]
    W[Workflow durable commit]

    F --> C
    C --> D
    D --> B
    M --> B
    B -->|experimental/production candidate| S
    B -->|verification only| O
    S --> R
    O --> R
    R --> W
```

No run may silently switch backends after creation. Persist the backend identity and exact implementation revision with the run definition or plan so restart uses the same semantic authority.

```mermaid
sequenceDiagram
    participant W as Workflow coordinator
    participant C as Workflow CPN boundary
    participant P as projectkoios.petrinet.cpn
    participant B as Selected backend
    participant R as Workflow repository

    W->>C: advance exact run revision
    C->>P: validate definition and marking
    C->>B: enumerate / fire selected binding
    B-->>C: canonical result
    C->>P: validate projected result
    C-->>W: accepted firing evidence
    W->>R: compare-and-swap commit
```

Do not add scheduling, persistence, effects, or third-party live objects to the canonical Petri-net packages.
