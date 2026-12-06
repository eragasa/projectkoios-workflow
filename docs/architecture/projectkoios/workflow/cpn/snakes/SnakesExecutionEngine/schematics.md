# `SnakesExecutionEngine` schematics

## Responsibility

```mermaid
classDiagram
    class SnakesExecutionEngine {
        +enabled_bindings(definition, marking) CanonicalBindingSet
        +fire(definition, marking, binding) CanonicalFiringResult
    }
    class RestrictedSnakesProfile {
        +validate(definition, marking)
    }
    class SnakesNetFactory {
        +reconstruct(definition, marking) LiveSnakesNet
    }
    class LiveSnakesNet {
        <<ephemeral>>
    }
    class CanonicalFiringResult {
        +selected_binding
        +predecessor_marking
        +successor_marking
        +token_occurrence_evidence
    }

    SnakesExecutionEngine --> RestrictedSnakesProfile : validates through
    SnakesExecutionEngine --> SnakesNetFactory : reconstructs through
    SnakesNetFactory --> LiveSnakesNet : creates temporarily
    SnakesExecutionEngine --> CanonicalFiringResult : returns
```

The live net exists only during one enablement or firing operation. The caller receives canonical values suitable for validation and durable commit.
