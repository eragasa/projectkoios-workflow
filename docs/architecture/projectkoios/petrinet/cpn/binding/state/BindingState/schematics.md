# `BindingState` schematics

## Responsibility

```mermaid
flowchart TD
    T[CpnTransitionName]
    V1[BindingVariableState 1]
    VN[BindingVariableState n]
    S[BindingState]
    D[Deterministic typed mapping]

    T --> S
    V1 --> S
    VN --> S
    S --> D
```

The assignment edges are ordered. No sorting step exists between live binding
construction and canonical state serialization.
