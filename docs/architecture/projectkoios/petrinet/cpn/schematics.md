# `projectkoios.petrinet.cpn` schematics

## Responsibility

The class model is backend-independent and contains only canonical values and pure semantic operations.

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
    class ColoredPetriNetMarking {
        +identity
        +definition_identity
        +places
    }
    class ColoredPetriNetTransitionEnabler {
        +execute(definition, marking)
    }
    class ColoredPetriNetBindingSelector {
        +execute(definition, enablement, directive)
    }
    class ColoredPetriNetTransitionFirer {
        +execute(firing_input)
    }
    class ColoredPetriNetBinding {
        +transition_identity
        +assignments
    }
    class ColoredPetriNetFiringAudit {
        +consumed_occurrences
        +read_occurrences
        +inhibitor_evaluations
        +produced_tokens
    }
    class ColoredPetriNetFiringResult {
        +firing_input
        +successor_marking
        +audit
    }

    ColoredPetriNetDefinition "1" --> "many" ColoredPetriNetMarking : constrains
    ColoredPetriNetTransitionEnabler --> ColoredPetriNetDefinition
    ColoredPetriNetTransitionEnabler --> ColoredPetriNetMarking
    ColoredPetriNetTransitionEnabler --> ColoredPetriNetBinding : enumerates
    ColoredPetriNetBindingSelector --> ColoredPetriNetBinding : selects
    ColoredPetriNetTransitionFirer --> ColoredPetriNetBinding : validates
    ColoredPetriNetTransitionFirer --> ColoredPetriNetFiringResult : returns
    ColoredPetriNetFiringResult --> ColoredPetriNetFiringAudit : owns occurrence evidence
```

The semantic flow keeps enablement, selection, and firing distinct.

```mermaid
flowchart LR
    D[Canonical definition]
    M[Canonical predecessor marking]
    E[Complete deterministic enablement]
    S[Explicit deterministic selection]
    F[One identity-closed firing]
    N[Canonical successor marking]
    A[Firing audit]

    D --> E
    M --> E
    E --> S
    S --> F
    D --> F
    M --> F
    F --> N
    F --> A
```
