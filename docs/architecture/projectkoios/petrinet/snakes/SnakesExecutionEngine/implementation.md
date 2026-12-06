# `SnakesExecutionEngine` implementation

## Responsibility

Implement `SnakesExecutionEngine` as a nominal final service rather than a subclassable domain extension point. Private translation helpers enforce the closed profile; no generic factory or plugin extension surface is public.

Every call validates canonical inputs, reconstructs a fresh `snakes.nets.PetriNet`, performs one bounded enablement or firing operation, projects canonical outputs, and releases the live net.

```mermaid
sequenceDiagram
    participant C as Caller
    participant E as SnakesExecutionEngine
    participant V as Canonical CPN validators
    participant S as snakes.nets.PetriNet

    C->>E: enabled_bindings(definition, marking)
    E->>V: validate definition and marking
    E->>S: reconstruct places, transitions, arcs, and marking
    E->>S: Transition.modes() for each transition
    S-->>E: substitutions
    E-->>C: canonical ordered binding set
```

```mermaid
sequenceDiagram
    participant C as Caller
    participant E as SnakesExecutionEngine
    participant V as Canonical CPN validators
    participant S as snakes.nets.PetriNet

    C->>E: fire(definition, marking, selected binding)
    E->>V: validate exact selected binding
    E->>S: reconstruct fresh net
    E->>S: locate matching SNAKES substitution
    E->>S: Transition.fire(substitution)
    S-->>E: mutated ephemeral marking
    E->>V: validate projected successor and occurrence evidence
    E-->>C: canonical firing result
```

Failures use closed Project Koios categories for invalid profile input, incompatible SNAKES behavior, unavailable binding, firing failure, and projection failure. Exceptions from SNAKES never become an implicit retry, alternate binding, or native-engine fallback.

The first tests compare enablement and firing with the native conformance oracle and exercise a real cyclic net through canonical reconstruction after every firing. Production reliance remains blocked until the fork and licensing gates close.
