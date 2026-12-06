# `projectkoios.petrinet.cpn` implementation

## Responsibility

Implement canonical CPN values as frozen, bounded, nominal records with deterministic validation and canonical JSON identities. The package has no dependency on SNAKES, Workflow persistence, scientific owners, or effect adapters.

The current `projectkoios.workflow.petrinet.colored` source is the migration baseline. Migration must preserve bytes and behavior before compatibility imports are retired.

```mermaid
flowchart TD
    L[Existing projectkoios.workflow.petrinet.colored]
    V[Canonical vector and identity comparison]
    C[projectkoios.petrinet.cpn]
    O[Bounded native conformance oracle]
    S[projectkoios.petrinet.snakes]
    P[Production backend selection]

    L --> V
    C --> V
    V -->|exact parity| O
    C --> S
    O --> P
    S --> P
    P -->|one selected backend per run| R[Workflow runtime]
```

Construction and deserialization validate closed references, identity uniqueness, color compatibility, token multiplicity, expression typing, variable binding, and canonical ordering. Definitions and markings are immutable; correction creates a new identity rather than mutating retained state. Place capacity is not part of the current migration baseline and requires a separate schema and compatibility task before introduction.

The native transition enabler and firer remain available only for validation and conformance comparison after SNAKES becomes authoritative. Production code must not choose both engines or silently fall back between them.

```mermaid
sequenceDiagram
    participant W as Workflow compiler/runtime
    participant C as projectkoios.petrinet.cpn
    participant B as Selected firing backend

    W->>C: validate definition and marking
    C-->>W: canonical validated values
    W->>B: enabled bindings / selected firing
    B-->>W: canonical binding and successor evidence
    W->>C: validate projected result
    C-->>W: accepted canonical successor
```
