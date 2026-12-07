# `ColoredPetriNetComposer` implementation

## Responsibility

Expose composition as a pure typed action. Sort semantically unordered inputs by identity while preserving definition-owned ordered fields, and recompute fragment identities rather than trusting callers.

```mermaid
sequenceDiagram
    participant C as Compiler
    participant P as ColoredPetriNetComposer
    participant V as projectkoios.petrinet.cpn validators

    C->>P: compose immutable fragments and typed connections
    P->>P: canonicalize, namespace, resolve, and flatten
    P->>V: validate produced definition
    V-->>P: accepted definition or closed issues
    P-->>C: definition, fragment map, and composition evidence
```

Tests compose equal fragments in different caller orders, compare output to independently stated flat reference nets, and cover cyclic patterns, shared result tokens, fan-out, joins, retries, approval, timer, and external-effect fragments.
