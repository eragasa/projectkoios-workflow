# `projectkoios.petrinet.cpn` implementation

## Responsibility

Implement canonical CPN values as frozen, bounded, nominal records with deterministic validation, owner-scoped identifiers, canonical content identities, and exact semantics versions. The package has no dependency on SNAKES, Workflow persistence, scientific owners, or effect adapters.

The former `projectkoios.workflow.petrinet.colored` source was the migration baseline, not the target API. The unreleased migration moves its implementation into focused `projectkoios.petrinet.cpn` modules and declares actual `Cpn*` classes. It preserves canonical JSON bytes, content-identity domains, validation behavior, and semantic results; it intentionally does not preserve Python class names or module identities through aliases.

`__init__.py` remains minimal and does not re-export the package surface. Module ownership is explicit:

| Module | Owned declarations |
| --- | --- |
| `identity.py` | nominal ABCs `CpnOwnerScopedIdentifier`, `CpnContentIdentity`, and `CpnSemanticsVersion` |
| `values.py` | `CpnValueKind`, `CpnValue`, `CpnColorIdentifier`, `CpnTokenIdentifier`, `CpnToken` |
| `markings.py` | definition/place/transition/marking identifiers, `CpnBindingVariableName`, `CpnPlaceMarking`, `CpnMarking`, `CpnBindingAssignment`, `CpnBinding` |
| `expressions.py` | closed value and guard expressions, token patterns/templates, input/output inscriptions |
| `definitions.py` | color/place/transition/arc definitions, selection policy, `CpnDefinition` |
| `validation.py` | definition and marking validators plus structured validation results |
| `enablement.py` | `CpnTransitionEnabler` and complete enablement results |
| `selection.py` | `CpnBindingSelector`, directives, and selection results |
| `firing.py` | firing input, occurrence audit, failure/result records, and `CpnTransitionFirer` |

The old `projectkoios.workflow.petrinet.colored` namespace is removed only after repository imports and tests use the owning `Cpn*` modules. No compatibility aliases or root-package re-export layer are introduced.

```mermaid
flowchart TD
    Y[identity.py]
    V[values.py]
    M[markings.py]
    X[expressions.py]
    D[definitions.py]
    A[validation.py]
    E[enablement.py]
    S[selection.py]
    F[firing.py]
    I[__init__.py: no class re-exports]

    Y --> V
    Y --> M
    Y --> D
    Y --> E
    Y --> S
    Y --> F
    V --> M
    M --> X
    X --> D
    D --> A
    A --> E
    E --> S
    S --> F
    I -. package metadata only .-> V
```

```mermaid
flowchart TD
    L[Existing projectkoios.workflow.petrinet.colored migration input]
    M[Move implementation and declare actual Cpn classes]
    V[Canonical JSON, identity-domain, and semantic comparison]
    C[Focused projectkoios.petrinet.cpn modules]
    O[Bounded native conformance oracle]
    S[projectkoios.petrinet.snakes]
    P[Production backend selection]

    L --> M
    M --> C
    L --> V
    C --> V
    V -->|exact parity| O
    C --> S
    O --> P
    S --> P
    P -->|one selected backend per run| R[Workflow runtime]
```

Construction and deserialization validate closed references, identifier uniqueness, color compatibility, token multiplicity, expression typing, variable binding, and canonical ordering. Definitions and markings are immutable; correction creates a new identifier or content identity rather than mutating retained state. Place capacity is not part of the current migration baseline and requires a separate schema and compatibility task before introduction.

The native transition enabler and firer remain available only for validation and conformance comparison after SNAKES becomes authoritative. Production code must not choose both engines or silently fall back between them.

```mermaid
sequenceDiagram
    participant W as Workflow compiler/runtime
    participant C as projectkoios.petrinet.cpn
    participant B as Selected firing backend

    W->>C: validate definition and marking
    C-->>W: canonical validated values
    W->>B: enabled bindings / selected firing
    B-->>W: canonical binding and successor evidence
    W->>C: validate projected result
    C-->>W: accepted canonical successor
```
