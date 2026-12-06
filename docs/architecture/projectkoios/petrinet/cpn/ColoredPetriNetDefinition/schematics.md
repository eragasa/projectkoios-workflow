# `ColoredPetriNetDefinition` schematics

## Responsibility

```mermaid
classDiagram
    class ColoredPetriNetDefinition {
        +identity
        +colors
        +places
        +transitions
        +arcs
        +transition_priority
        +selection_policy
    }
    class ColoredPetriNetColorDefinition {
        +identity
        +allowed_value_kinds
    }
    class ColoredPetriNetPlaceDefinition {
        +identity
        +allowed_color_identities
    }
    class ColoredPetriNetTransitionDefinition {
        +identity
        +input_variable_identities
        +external_output_variable_identities
        +guard
    }
    class ColoredPetriNetArcDefinition {
        +identity
        +place_identity
        +transition_identity
        +input_inscription
        +output_inscription
    }

    ColoredPetriNetDefinition *-- ColoredPetriNetColorDefinition
    ColoredPetriNetDefinition *-- ColoredPetriNetPlaceDefinition
    ColoredPetriNetDefinition *-- ColoredPetriNetTransitionDefinition
    ColoredPetriNetDefinition *-- ColoredPetriNetArcDefinition
    ColoredPetriNetPlaceDefinition --> ColoredPetriNetColorDefinition
    ColoredPetriNetArcDefinition --> ColoredPetriNetPlaceDefinition
    ColoredPetriNetArcDefinition --> ColoredPetriNetTransitionDefinition
```

Every reference closes within one immutable definition and contributes to its canonical content identity.
