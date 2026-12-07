# `SnakesExecutionEngine` implementation

## Responsibility

Implement `SnakesExecutionEngine` in `projectkoios.petrinet.snakes.engine` as a small final façade rather than a subclassable domain extension point. Focused OOP collaborators own dependency loading, profile validation, SNAKES-net construction, conversion from SNAKES modes and firings to canonical CPN records, and canonical conformance. No generic factory or plugin extension surface is public.

`SnakesRuntimeLoader` is the one runtime-interchangeable boundary and is therefore a nominal abstract base class. `ExactSnakesRuntimeLoader` is the default exact-revision implementation. The other spike collaborators are final concrete classes; the façade rejects alternate implementations because their policies are part of the reviewed restricted profile.

Every call validates canonical inputs, reconstructs a fresh `snakes.nets.PetriNet`, performs one bounded enablement or firing operation, converts the runtime outputs into canonical CPN records, and releases the live net.

```mermaid
sequenceDiagram
    participant C as Caller
    participant E as SnakesExecutionEngine
    participant L as SnakesRuntimeLoader
    participant V as SnakesProfileValidator
    participant T as SnakesNetTranslator
    participant M as SnakesModeToCpnBindingConverter
    participant O as SnakesConformanceOracle
    participant S as snakes.nets.PetriNet

    C->>E: enabled_bindings(definition, marking)
    E->>V: validate closed profile
    E->>L: load exact runtime
    E->>T: construct(runtime, definition, marking)
    T->>S: create places, transitions, arcs, and marking
    E->>M: enumerate(definition, constructed net)
    M->>S: Transition.modes()
    S-->>M: substitutions
    E->>O: compare observed and canonical binding sets
    O-->>E: canonical ordered binding set
    E-->>C: canonical ordered binding set
```

```mermaid
sequenceDiagram
    participant C as Caller
    participant E as SnakesExecutionEngine
    participant V as SnakesProfileValidator
    participant T as SnakesNetTranslator
    participant M as SnakesModeToCpnBindingConverter
    participant F as SnakesFiringToCpnConverter
    participant O as SnakesConformanceOracle
    participant S as snakes.nets.PetriNet

    C->>E: fire(CpnFiringInput)
    E->>V: validate closed profile
    E->>T: reconstruct fresh net
    E->>M: enumerate and convert current modes
    E->>O: compare current enablement
    E->>F: select mode and convert complete input audit
    E->>S: Transition.fire(substitution)
    S-->>F: mutated ephemeral marking
    F-->>E: converted produced-token audit and place markings
    E->>O: compare complete audit and canonical successor
    E-->>C: canonical CpnFiringResult
```

Failures use closed Project Koios categories for invalid profile input, incompatible SNAKES behavior, unavailable binding, firing failure, and conversion failure. Exceptions from SNAKES never become an implicit retry, alternate binding, or native-engine fallback.

The first tests compare enablement and firing with the native conformance oracle and exercise a real cyclic net through canonical reconstruction after every firing. Production reliance remains blocked until the fork and licensing gates close.
