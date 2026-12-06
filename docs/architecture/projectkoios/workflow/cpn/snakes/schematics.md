# `projectkoios.workflow.cpn.snakes` schematics

## Responsibility

The class view separates canonical Workflow state from live SNAKES objects.

```mermaid
classDiagram
    class CanonicalNetDefinition {
        +definition_identity
        +places
        +transitions
        +arcs
        +restricted_expressions
    }
    class CanonicalMarking {
        +net_instance_identity
        +revision
        +identified_tokens
    }
    class CanonicalBinding {
        +transition_identity
        +variable_bindings
        +consumed_occurrences
        +read_occurrences
    }
    class RestrictedSnakesProfile {
        +validate_definition()
        +validate_expression()
        +validate_token_value()
    }
    class SnakesNetFactory {
        +reconstruct()
    }
    class SnakesExecutionEngine {
        +enabled_bindings()
        +fire()
        +project_marking()
    }
    class LiveSnakesNet {
        <<ephemeral>>
    }
    class WorkflowRunCoordinator {
        +select_binding()
        +commit_firing()
    }
    class DurableWorkflowRunRepository {
        <<abstract>>
        +load_revision()
        +commit_firing()
    }

    RestrictedSnakesProfile --> CanonicalNetDefinition : validates
    RestrictedSnakesProfile --> CanonicalMarking : validates
    SnakesNetFactory --> CanonicalNetDefinition : consumes
    SnakesNetFactory --> CanonicalMarking : consumes
    SnakesNetFactory --> LiveSnakesNet : reconstructs
    SnakesExecutionEngine --> LiveSnakesNet : owns temporarily
    SnakesExecutionEngine --> CanonicalBinding : projects
    SnakesExecutionEngine --> CanonicalMarking : projects
    WorkflowRunCoordinator --> SnakesExecutionEngine : invokes
    WorkflowRunCoordinator --> DurableWorkflowRunRepository : compare-and-swap commit
```

The firing data flow is single-writer and transactionally bounded around the
canonical result, not around the ephemeral SNAKES object.

```mermaid
flowchart LR
    D[Canonical net definition]
    M[Durable canonical marking revision]
    V[Restricted-profile validation]
    R[Reconstruct ephemeral SNAKES net]
    E[Enumerate enabled modes]
    S[Workflow deterministic selection]
    F[Fire selected SNAKES mode]
    P[Project canonical binding and successor marking]
    C[Atomic firing and marking commit]
    H[Append-only replay history]

    D --> V
    M --> V
    V --> R
    R --> E
    E --> S
    S --> F
    F --> P
    P --> C
    C --> H
    C --> M
```

Replay consumes the retained definition, predecessor marking, selected binding,
and successor evidence. It does not deserialize a live SNAKES object or repeat
an external effect.
