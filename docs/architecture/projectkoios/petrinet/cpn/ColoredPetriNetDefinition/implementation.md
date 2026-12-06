# `ColoredPetriNetDefinition` implementation

## Responsibility

Construct definitions through a deterministic composer or strict canonical deserializer, then reject open references, duplicate identities, incompatible colors, unbound variables, unsupported expressions, and noncanonical ordering. Do not add place capacity during this compatibility-preserving move.

```mermaid
flowchart TD
    I[Canonical input records]
    R[Close references]
    T[Validate colors and expressions]
    C[Validate input modes and arc compatibility]
    O[Canonical ordering]
    H[Compute definition identity]
    D[Immutable ColoredPetriNetDefinition]

    I --> R
    R --> T
    T --> C
    C --> O
    O --> H
    H --> D
```

Workflow plans retain the exact serialized definition. A correction produces a new version and digest; no retained definition is mutated in place.
