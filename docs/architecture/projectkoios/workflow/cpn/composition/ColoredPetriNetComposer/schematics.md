# `ColoredPetriNetComposer` schematics

## Responsibility

```mermaid
classDiagram
    class ColoredPetriNetComposer {
        +compose(fragments, connections)
    }
    class ColoredPetriNetFragment
    class TypedPortConnection
    class ColoredPetriNetComposition {
        +definition
        +fragment_map
        +composition_evidence
    }
    class ColoredPetriNetDefinition {
        <<projectkoios.petrinet.cpn>>
    }

    ColoredPetriNetComposer --> ColoredPetriNetFragment : canonicalizes
    ColoredPetriNetComposer --> TypedPortConnection : validates
    ColoredPetriNetComposer --> ColoredPetriNetComposition : returns
    ColoredPetriNetComposition --> ColoredPetriNetDefinition : contains
```

```mermaid
flowchart TD
    I[Fragments and connections]
    C[Canonicalize identities]
    V[Validate ports and inheritance]
    N[Namespace internals]
    P[Resolve priorities]
    F[Flatten arcs, guards, and inscriptions]
    O[ColoredPetriNetComposition]

    I --> C
    C --> V
    V --> N
    N --> P
    P --> F
    F --> O
```

The produced definition is subsequently validated by `projectkoios.petrinet.cpn`.
