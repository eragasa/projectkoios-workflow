# `ColoredPetriNetTransitionFirer` schematics

## Responsibility

```mermaid
flowchart TD
    M[Exact predecessor marking]
    B[Exact selected binding]
    X[Optional admitted external-output binding]
    V[Revalidate identity closure and enabledness]
    C[Consume exact occurrences]
    R[Retain read occurrences]
    I[Confirm inhibitor absence]
    P[Produce canonical occurrences]
    N[Successor marking]
    A[Firing audit]

    M --> V
    B --> V
    X --> V
    V --> C
    V --> R
    V --> I
    C --> P
    R --> P
    I --> P
    P --> N
    P --> A
```

Provider failure or ambiguity never enters this operation as a successful external-output binding.
