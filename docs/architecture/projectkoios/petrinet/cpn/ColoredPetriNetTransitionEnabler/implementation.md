# `ColoredPetriNetTransitionEnabler` implementation

## Responsibility

Keep native enumeration pure, bounded, and deterministic. Guard evaluation defects become closed enablement failures rather than implicit false values or uncategorized exceptions. Inhibitor arcs are nonbinding absence tests; read arcs bind without consuming.

```mermaid
sequenceDiagram
    participant C as Conformance caller
    participant E as ColoredPetriNetTransitionEnabler
    participant D as Definition validator
    participant M as Marking validator

    C->>E: enabled_bindings(definition, marking)
    E->>D: validate exact definition
    E->>M: validate exact marking
    E->>E: enumerate and canonicalize all modes
    E-->>C: complete result or closed failure
```

Conformance covers repeated anonymous tokens, identified tokens, multiple assignments, guard type failures, deduplication, and caller-order independence. This native implementation is not an automatic production fallback for SNAKES.
