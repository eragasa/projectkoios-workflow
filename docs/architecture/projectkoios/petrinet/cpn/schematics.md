# `projectkoios.petrinet.cpn` schematics

## Responsibility

Package paths express semantic ownership. Every package initializer contains documentation only; callers import from the owning leaf module.

```mermaid
flowchart LR
    C[Caller]
    D[definition.name]
    M[marking.identifier]
    E[enablement.result.identity]
    S[selection.result.record]
    F[firing.result.record]
    N[transition.enabler.service]
    B[binding.selector.service]
    T[transition.firer.service]
    I[Package initializers]

    C --> D
    C --> M
    C --> E
    C --> S
    C --> F
    C --> N
    C --> B
    C --> T
    I -. documentation only .-> C
```

The class model is backend-independent and contains only canonical values and pure semantic operations.

```mermaid
classDiagram
    class CpnOwnerScopedName {
        <<abstract>>
        +str value
        +name_domain()
        +semantic_key()
    }
    class CpnOwnerScopedIdentifier {
        <<abstract>>
        +str value
        +identifier_domain()
        +semantic_key()
    }
    class CpnContentIdentity {
        <<abstract>>
        +str value
        +content_identity_domain()
        +semantic_key()
    }
    class CpnSemanticsVersion {
        <<abstract>>
        +str value
        +semantics_domain()
        +semantic_key()
    }
    class CpnDefinitionName
    class CpnMarkingIdentifier
    class CpnFiringResultContentIdentity
    class CpnTransitionFirerVersion
    class CpnDefinition
    class CpnMarking
    class CpnTransitionEnabler {
        +execute(definition, marking)
    }
    class CpnBindingSelector {
        +execute(definition, enablement, directive)
    }
    class CpnTransitionFirer {
        +execute(firing_input)
    }
    class CpnBinding
    class BindingState {
        +CpnTransitionName transition_name
        +tuple variables
        +from_binding(binding)
        +to_binding()
    }
    class CpnFiringAudit
    class CpnFiringResult

    CpnOwnerScopedName <|-- CpnDefinitionName
    CpnOwnerScopedIdentifier <|-- CpnMarkingIdentifier
    CpnContentIdentity <|-- CpnFiringResultContentIdentity
    CpnSemanticsVersion <|-- CpnTransitionFirerVersion
    CpnDefinition --> CpnMarking : constrains
    CpnTransitionEnabler --> CpnBinding : enumerates
    CpnBinding --> BindingState : canonical state
    CpnBindingSelector --> CpnBinding : selects
    CpnTransitionFirer --> CpnFiringResult : returns
    CpnFiringResult --> CpnFiringAudit : owns
```

Content identities use the shared Project Koios typed-record boundary.

```mermaid
flowchart LR
    O[Semantic operation]
    M[Typed domain mapping]
    D[from_dict]
    J[to_json]
    H[SHA-256]
    I[Cpn ContentIdentity]

    O --> M
    M --> D
    D --> J
    J --> H
    H --> I
```

Enablement, selection, and firing remain separate operations.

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
