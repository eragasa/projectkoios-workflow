# `ColoredPetriNetMarking` schematics

## Responsibility

```mermaid
classDiagram
    class ColoredPetriNetMarking {
        +identity
        +definition_identity
        +places
    }
    class ColoredPetriNetPlaceMarking {
        +place_identity
        +tokens
    }
    class ColoredPetriNetToken {
        +color_identity
        +value
        +token_identity
    }

    ColoredPetriNetMarking *-- ColoredPetriNetPlaceMarking
    ColoredPetriNetPlaceMarking *-- ColoredPetriNetToken : repeated anonymous tokens preserve multiplicity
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
