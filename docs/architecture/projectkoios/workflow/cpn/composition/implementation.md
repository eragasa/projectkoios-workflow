# `projectkoios.workflow.cpn.composition` implementation

## Responsibility

Implement composition from the Frankenstein CPN specifications with independent validation in Workflow. Reject incompatible colors, directions, multiplicity, unresolved ports, undeclared collisions, incomplete inheritance evidence, and ambiguous priority.

```mermaid
flowchart TD
    F[Immutable fragments]
    C[Typed connections]
    V[Validate ports, colors, direction, and multiplicity]
    N[Namespace internal identities]
    P[Resolve global priority and ordering]
    L[Flatten transitions, arcs, guards, and inscriptions]
    D[Canonical projectkoios.petrinet.cpn definition]
    E[Fragment map and composition evidence]

    F --> V
    C --> V
    V --> N
    N --> P
    P --> L
    L --> D
    L --> E
```

Retain a fragment-to-flat-identity map for provenance and visualization. The map does not affect canonical validation, enablement, selection, or firing.
