# `CpnDefinition` schematics

## Responsibility

```mermaid
classDiagram
    class CpnDefinition {
        +identifier: CpnDefinitionName
        +colors
        +places
        +transitions
        +arcs
        +transition_priority
        +selection_policy
    }
    class CpnColorDefinition {
        +identifier: CpnColorName
        +allowed_value_kinds
    }
    class CpnPlaceDefinition {
        +identifier: CpnPlaceName
        +allowed_color_names
    }
    class CpnTransitionDefinition {
        +identifier: CpnTransitionName
        +input_variable_names
        +external_output_variable_names
        +guard
    }
    class CpnArcDefinition {
        +identifier: CpnArcName
        +place_name: CpnPlaceName
        +transition_name: CpnTransitionName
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

Every reference closes within one immutable definition identified by its owner-scoped `CpnDefinitionName`.
