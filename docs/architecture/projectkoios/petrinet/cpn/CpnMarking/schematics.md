# `CpnMarking` schematics

## Responsibility

```mermaid
classDiagram
    class CpnMarking {
        +identity
        +definition_identity
        +places
    }
    class CpnPlaceMarking {
        +place_identity
        +tokens
    }
    class CpnToken {
        +color_identity
        +value
        +token_identity
    }

    CpnMarking *-- CpnPlaceMarking
    CpnPlaceMarking *-- CpnToken : repeated anonymous tokens preserve multiplicity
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
