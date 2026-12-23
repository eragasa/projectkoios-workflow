# `BindingVariableState` schematics

## Responsibility

```mermaid
flowchart LR
    N[CpnBindingVariableName]
    V[CpnValue]
    A[BindingVariableState]
    S[Ordered BindingState tuple]

    N --> A
    V --> A
    A --> S
```

The pair is nominal and immutable. Tuple position is owned by the enclosing
`BindingState`, not by a sortable field on the assignment.
