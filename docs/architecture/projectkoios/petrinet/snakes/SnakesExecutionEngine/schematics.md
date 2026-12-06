# `SnakesExecutionEngine` schematics

## Responsibility

```mermaid
classDiagram
    class SnakesExecutionEngine {
        <<final>>
        +enabled_bindings(definition, marking) CanonicalBindingSet
        +fire(definition, marking, binding) CanonicalFiringResult
    }
    class ColoredPetriNetDefinition {
        <<canonical>>
    }
    class ColoredPetriNetMarking {
        <<canonical>>
    }
    class PetriNet {
        <<ephemeral snakes.nets>>
    }
    class Substitution {
        <<ephemeral snakes.data>>
    }
    class CanonicalBindingSet
    class CanonicalFiringResult

    SnakesExecutionEngine --> ColoredPetriNetDefinition : validates and translates
    SnakesExecutionEngine --> ColoredPetriNetMarking : reconstructs and projects
    SnakesExecutionEngine --> PetriNet : creates temporarily
    PetriNet --> Substitution : enumerates modes
    SnakesExecutionEngine --> CanonicalBindingSet : returns
    SnakesExecutionEngine --> CanonicalFiringResult : returns
```

```mermaid
stateDiagram-v2
    [*] --> Validate
    Validate --> Reconstruct: accepted canonical input
    Validate --> ClosedFailure: rejected profile input
    Reconstruct --> EnumerateOrFire
    EnumerateOrFire --> Project
    EnumerateOrFire --> ClosedFailure: incompatible SNAKES behavior
    Project --> Release
    Project --> ClosedFailure: projection failure
    Release --> [*]
    ClosedFailure --> Release
```

The live net and substitutions exist only inside one call. Callers receive canonical values suitable for validation and durable commit.
