# `projectkoios.petrinet.snakes` schematics

## Responsibility

The package translates between canonical CPN values and the general SNAKES Petri-net runtime.

```mermaid
classDiagram
    class CpnDefinition {
        <<canonical>>
        +identifier: CpnDefinitionIdentifier
    }
    class CpnMarking {
        <<canonical>>
        +identifier: CpnMarkingIdentifier
        +definition_identifier: CpnDefinitionIdentifier
        +places
    }
    class CpnBinding {
        <<canonical>>
        +transition_identifier: CpnTransitionIdentifier
        +variables
    }
    class CpnBindingVariable {
        <<canonical>>
        +name: CpnBindingVariableName
        +value: CpnValue
    }
    class CpnFiringAudit {
        <<canonical>>
        +consumed_occurrences
        +read_occurrences
        +inhibitor_evaluations
        +produced_tokens
    }
    class CpnFiringResult {
        <<canonical>>
        +successor_marking
        +audit
    }
    class SnakesExecutionEngine {
        <<final facade>>
        +enabled_bindings(definition, marking)
        +fire(firing_input)
    }
    class SnakesRuntimeLoader {
        <<abstract>>
        +load()
    }
    class ExactSnakesRuntimeLoader {
        <<final>>
        +load()
    }
    class SnakesProfileValidator {
        <<final>>
        +validate(definition, marking)
    }
    class SnakesNetTranslator {
        <<final>>
        +construct(runtime, definition, marking)
    }
    class SnakesModeToCpnBindingConverter {
        <<final>>
        +enumerate(definition, constructed)
    }
    class SnakesFiringToCpnConverter {
        <<final>>
        +select_mode(...)
        +prepare_fire(...)
        +convert_audit(...)
        +convert_successor_places(...)
    }
    class SnakesConformanceOracle {
        <<final>>
        +enabled_bindings(...)
        +audit(...)
        +successor(...)
    }
    class PetriNet {
        <<snakes.nets>>
        +place()
        +transition()
        +get_marking()
        +set_marking()
    }
    class Transition {
        <<snakes.nets>>
        +modes()
        +fire(substitution)
    }
    class Marking {
        <<snakes.nets>>
    }

    SnakesRuntimeLoader <|-- ExactSnakesRuntimeLoader
    SnakesExecutionEngine --> SnakesRuntimeLoader : loads exact runtime
    SnakesExecutionEngine --> SnakesProfileValidator : validates
    SnakesExecutionEngine --> SnakesNetTranslator : reconstructs
    SnakesExecutionEngine --> SnakesModeToCpnBindingConverter : converts modes
    SnakesExecutionEngine --> SnakesFiringToCpnConverter : converts firings
    SnakesExecutionEngine --> SnakesConformanceOracle : compares semantics
    SnakesProfileValidator --> CpnDefinition
    SnakesProfileValidator --> CpnMarking
    SnakesModeToCpnBindingConverter --> CpnBinding : produces
    CpnBinding *-- CpnBindingVariable : ordered bound variables
    SnakesFiringToCpnConverter --> CpnFiringAudit : produces
    CpnFiringResult --> CpnFiringAudit : owns occurrence evidence
    SnakesNetTranslator --> PetriNet : owns temporarily
    PetriNet *-- Transition
    PetriNet --> Marking
```

The trust boundary excludes SNAKES' dynamic facilities.

```mermaid
flowchart LR
    subgraph Allowed[Restricted adapter surface]
        P[PetriNet / Place / Transition]
        A[Value / Variable / Test / Inhibitor / MultiArc]
        X[Generated-only Expression plus fixed private wrapper constructor]
        M[Marking / Substitution / modes / fire]
    end

    subgraph Rejected[Rejected boundaries]
        D[declare / caller-controlled globals]
        E[Caller-provided Python expressions]
        G[plugin loading]
        N[PNML ingestion]
        K[pickle / live-object persistence]
    end

    C[Canonical Project Koios CPN values] --> Allowed
    Allowed --> R[Canonical binding and successor]
    Rejected -. blocked .-> Allowed
```

Workflow invokes the adapter but remains the sole durable writer.

```mermaid
sequenceDiagram
    participant W as Workflow
    participant A as SnakesExecutionEngine
    participant S as Ephemeral SNAKES net
    participant R as Durable Workflow repository

    W->>A: enable or fire canonical input
    A->>S: reconstruct trusted net
    S-->>A: modes or successor marking
    A-->>W: canonical result
    W->>R: compare-and-swap durable commit
    Note over A,S: live objects are released before persistence
```
