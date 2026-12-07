# `CpnDefinition` schematics

## Responsibility

```mermaid
classDiagram
    class CpnDefinition {
        +identifier: CpnDefinitionIdentifier
        +colors
        +places
        +transitions
        +arcs
        +transition_priority
        +selection_policy
    }
    class CpnColorDefinition {
        +identifier: CpnColorIdentifier
        +allowed_value_kinds
    }
    class CpnPlaceDefinition {
        +identifier: CpnPlaceIdentifier
        +allowed_color_identifiers
    }
    class CpnTransitionDefinition {
        +identifier: CpnTransitionIdentifier
        +input_variable_names
        +external_output_variable_names
        +guard
    }
    class CpnArcDefinition {
        +identifier: CpnArcIdentifier
        +place_identifier: CpnPlaceIdentifier
        +transition_identifier: CpnTransitionIdentifier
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
