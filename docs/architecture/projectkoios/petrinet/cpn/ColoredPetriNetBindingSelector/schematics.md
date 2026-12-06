# `ColoredPetriNetBindingSelector` schematics

## Responsibility

```mermaid
flowchart TD
    E[Complete enablement result]
    D[Optional identity-bound directive]
    V[Validate definition, marking, and binding identities]
    P[Apply declared priority]
    O[Apply canonical binding order]
    S[One selected binding]

    E --> V
    D --> V
    V --> P
    P --> O
    O --> S
```

Selection does not redefine enabledness or reserve tokens. Replay retains the original selection evidence instead of selecting again.
