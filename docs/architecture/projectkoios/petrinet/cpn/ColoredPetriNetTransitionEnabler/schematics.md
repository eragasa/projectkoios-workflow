# `ColoredPetriNetTransitionEnabler` schematics

## Responsibility

```mermaid
flowchart TD
    D[Exact definition]
    M[Exact predecessor marking]
    A[Enumerate typed assignments]
    X[Evaluate consume/read/inhibit arcs]
    G[Evaluate restricted guards]
    C[Validate complete canonical bindings]
    K[Canonical deduplication and ordering]
    E[Complete enabled-binding tuple]

    D --> A
    M --> A
    A --> X
    X --> G
    G --> C
    C --> K
    K --> E
```

Enablement binds the exact definition and predecessor marking. It neither selects nor fires a transition.
