# `projectkoios.petrinet.cpn` schematics

## Responsibility

The package initializer is intentionally not the public class surface. Callers import from the module that owns each declaration.

```mermaid
flowchart LR
    I[__init__.py: package documentation and metadata only]
    C[Caller]
    Y[identity.py]
    V[values.py]
    M[markings.py]
    X[expressions.py]
    D[definitions.py]
    A[validation.py]
    E[enablement.py]
    S[selection.py]
    F[firing.py]

    C --> Y
    C --> V
    C --> M
    C --> X
    C --> D
    C --> A
    C --> E
    C --> S
    C --> F
    I -. no bulk re-exports .-> C
```

The class model is backend-independent and contains only canonical values and pure semantic operations.

```mermaid
classDiagram
    class CpnOwnerScopedIdentifier {
        <<abstract>>
        +identifier_domain()
    }
    class CpnContentIdentity {
        <<abstract>>
        +content_identity_domain()
    }
    class CpnSemanticsVersion {
        <<abstract>>
        +semantics_domain()
    }
    class CpnDefinitionIdentifier
    class CpnMarkingIdentifier
    class CpnFiringResultContentIdentity
    class CpnTransitionFirerVersion
    class CpnDefinition {
        +identity
        +colors
        +places
        +transitions
        +arcs
        +transition_priority
        +selection_policy
    }
    class CpnMarking {
        +identity
        +definition_identity
        +places
    }
    class CpnTransitionEnabler {
        +execute(definition, marking)
    }
    class CpnBindingSelector {
        +execute(definition, enablement, directive)
    }
    class CpnTransitionFirer {
        +execute(firing_input)
    }
    class CpnBinding {
        +transition_identity
        +assignments
    }
    class CpnFiringAudit {
        +consumed_occurrences
        +read_occurrences
        +inhibitor_evaluations
        +produced_tokens
    }
    class CpnFiringResult {
        +firing_input
        +successor_marking
        +audit
    }

    CpnOwnerScopedIdentifier <|-- CpnDefinitionIdentifier
    CpnOwnerScopedIdentifier <|-- CpnMarkingIdentifier
    CpnContentIdentity <|-- CpnFiringResultContentIdentity
    CpnSemanticsVersion <|-- CpnTransitionFirerVersion
    CpnDefinition "1" --> "many" CpnMarking : constrains
    CpnTransitionEnabler --> CpnDefinition
    CpnTransitionEnabler --> CpnMarking
    CpnTransitionEnabler --> CpnBinding : enumerates
    CpnBindingSelector --> CpnBinding : selects
    CpnTransitionFirer --> CpnBinding : validates
    CpnTransitionFirer --> CpnFiringResult : returns
    CpnFiringResult --> CpnFiringAudit : owns occurrence evidence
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
