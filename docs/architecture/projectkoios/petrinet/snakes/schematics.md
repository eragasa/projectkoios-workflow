# `projectkoios.petrinet.snakes` schematics

## Responsibility

The package translates between canonical CPN values and the general SNAKES Petri-net runtime.

```mermaid
classDiagram
    class ColoredPetriNetDefinition {
        <<canonical>>
        +identity
    }
    class ColoredPetriNetMarking {
        <<canonical>>
        +identity
        +definition_identity
        +places
    }
    class ColoredPetriNetBinding {
        <<canonical>>
        +transition_identity
        +assignments
    }
    class ColoredPetriNetFiringAudit {
        <<canonical>>
        +consumed_occurrences
        +read_occurrences
        +inhibitor_evaluations
        +produced_tokens
    }
    class ColoredPetriNetFiringResult {
        <<canonical>>
        +successor_marking
        +audit
    }
    class SnakesExecutionEngine {
        +enabled_bindings(definition, marking)
        +fire(definition, marking, binding)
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

    SnakesExecutionEngine --> ColoredPetriNetDefinition : validates and translates
    SnakesExecutionEngine --> ColoredPetriNetMarking : reconstructs and projects
    SnakesExecutionEngine --> ColoredPetriNetBinding : enumerates and validates
    SnakesExecutionEngine --> ColoredPetriNetFiringResult : returns
    ColoredPetriNetFiringResult --> ColoredPetriNetFiringAudit : owns occurrence evidence
    SnakesExecutionEngine --> PetriNet : owns temporarily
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
