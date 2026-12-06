# `ColoredPetriNetMarking` implementation

## Responsibility

Use immutable place-marking tuples with canonical token ordering while preserving anonymous multiplicity. Validate every place, color, value, and occurrence against the exact definition, and reject identified-token collisions across places or generations.

```mermaid
flowchart TD
    I[Place-indexed token input]
    P[Validate place membership]
    C[Validate color and canonical value]
    U[Validate occurrence uniqueness]
    O[Canonical multiset ordering]
    H[Compute marking identity]
    M[Immutable ColoredPetriNetMarking]

    I --> P
    P --> C
    C --> U
    U --> O
    O --> H
    H --> M
```

Persistence stores complete predecessor and successor marking identities with firing evidence. Database projections may optimize queries but never replace the marking as semantic state.
