# `BindingVariableState` implementation

## Responsibility

`BindingVariableState` is a frozen, slotted, keyword-only `BaseTypedRecord`.
Its mapping representation contains exactly `variable`, `kind`, and `value`.
The owning CPN value record decodes the kind/value pair before construction.

```mermaid
flowchart LR
    M[Closed assignment mapping]
    N[CpnBindingVariableName]
    V[CpnValue.from_kind_value]
    A[BindingVariableState]

    M --> N
    M --> V
    N --> A
    V --> A
```

Unknown fields, non-string names, malformed value kinds, and invalid value
payloads fail closed during `from_mapping`.
