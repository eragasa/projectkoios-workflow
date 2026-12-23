# `BindingState` implementation

## Responsibility

`BindingState` is a frozen, slotted, keyword-only `BaseTypedRecord`.
`from_binding` validates the exact `CpnBinding` type and converts each assignment
through `BindingVariableState` while preserving tuple order. `to_binding`
reconstructs exact nominal CPN values.

```mermaid
sequenceDiagram
    participant C as CpnBinding
    participant S as BindingState
    participant J as Core serialization
    C->>S: from_binding(binding=C)
    S->>J: to_json()
    J-->>S: from_json(payload)
    S-->>C: to_binding()
```

The compatibility `binding_state()` entry point delegates to this record's
canonical mapping, so old callers and new typed consumers share one semantic
implementation.
