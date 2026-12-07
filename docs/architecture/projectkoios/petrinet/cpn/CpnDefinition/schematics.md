# `CpnDefinition` schematics

## Responsibility

```mermaid
classDiagram
    class CpnDefinition {
        +identity
        +colors
        +places
        +transitions
        +arcs
        +transition_priority
        +selection_policy
    }
    class CpnColorDefinition {
        +identity
        +allowed_value_kinds
    }
    class CpnPlaceDefinition {
        +identity
        +allowed_color_identities
    }
    class CpnTransitionDefinition {
        +identity
        +input_variable_identities
        +external_output_variable_identities
        +guard
    }
    class CpnArcDefinition {
        +identity
        +place_identity
        +transition_identity
        +input_inscription
        +output_inscription
    }

    CpnDefinition *-- CpnColorDefinition
    CpnDefinition *-- CpnPlaceDefinition
    CpnDefinition *-- CpnTransitionDefinition
    CpnDefinition *-- CpnArcDefinition
    CpnPlaceDefinition --> CpnColorDefinition
    CpnArcDefinition --> CpnPlaceDefinition
    CpnArcDefinition --> CpnTransitionDefinition
```

Every reference closes within one immutable definition identified by its owner-scoped `CpnDefinitionIdentifier`.
