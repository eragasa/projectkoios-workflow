# `projectkoios` namespace implementation

## Responsibility

Implement namespace packages with explicit one-way dependencies and narrow curated exports.

```mermaid
flowchart TD
    B[projectkoios base and serialization contracts]
    C[projectkoios.petrinet.cpn]
    S[projectkoios.petrinet.snakes]
    W[projectkoios.workflow]
    O[Scientific and ingestion owners]
    T[Third-party projectkoios-snakes]

    B --> C
    B --> W
    C --> S
    T --> S
    C --> W
    S --> W
    W -. SDK contracts only .-> O
```

The base Workflow installation must not require scientific owner packages. The SNAKES dependency remains optional until its production gate closes, and no SNAKES live object crosses into canonical or durable records.

```mermaid
sequenceDiagram
    participant O as Owner package
    participant W as projectkoios.workflow
    participant C as projectkoios.petrinet.cpn
    participant S as projectkoios.petrinet.snakes

    O->>W: bounded owner contract or result
    W->>C: canonical definition and marking
    W->>S: enable or fire selected binding
    S-->>W: canonical CPN result
    W-->>O: retained opaque outcome reference
```

Namespace packages avoid broad re-exports. Compatibility moves preserve canonical bytes, identities, and behavior before old import paths are retired.
