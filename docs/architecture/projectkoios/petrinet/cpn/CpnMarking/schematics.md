# `CpnMarking` schematics

## Responsibility

```mermaid
classDiagram
    class CpnMarking {
        +identifier: CpnMarkingIdentifier
        +definition_identifier: CpnDefinitionIdentifier
        +places
    }
    class CpnPlaceMarking {
        +place_identifier: CpnPlaceIdentifier
        +tokens
    }
    class CpnToken {
        +color_identifier: CpnColorIdentifier
        +value
        +token_identifier: CpnTokenIdentifier?
    }
    class CpnMarkingState {
        +marking: CpnMarking
        +to_dict()
        +to_json()
        +from_dict()
        +from_json()
    }
    class CpnBinding {
        +transition_identifier: CpnTransitionIdentifier
        +variables
    }
    class CpnBindingVariable {
        +name: CpnBindingVariableName
        +value: CpnValue
    }

    CpnMarkingState --> CpnMarking : standard typed state
    CpnMarking *-- CpnPlaceMarking
    CpnPlaceMarking *-- CpnToken : repeated anonymous tokens preserve multiplicity
    CpnBinding *-- CpnBindingVariable : ordered bound variables
```

```mermaid
flowchart LR
    P[Predecessor marking]
    R[READ occurrence]
    C[CONSUME occurrence]
    I[INHIBIT absence]
    O[Produced occurrence]
    N[Successor marking]

    P --> R
    P --> C
    P --> I
    R --> N
    C -. removed .-> N
    I -. confirms absence .-> N
    O --> N
```

Anonymous multiplicity and identified occurrences both contribute to the canonical marking identity.
