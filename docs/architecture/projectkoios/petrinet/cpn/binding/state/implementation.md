# `projectkoios.petrinet.cpn.binding.state` implementation

## Responsibility

Both records inherit Mothership `BaseTypedRecord` and use final core JSON
boundaries. `_mapping` emits the established compatibility shape:
`transition` plus ordered `assignments`, each containing `variable`, `kind`, and
`value`.

```mermaid
flowchart LR
    MAP[Closed typed mapping]
    VAR[BindingVariableState.from_mapping]
    STATE[BindingState.from_mapping]
    BIND[CpnBinding]

    MAP --> VAR
    VAR --> STATE
    STATE --> BIND
```

Unknown fields, non-string transition or variable names, non-tuple assignments,
malformed CPN values, and duplicate variable names fail before a trusted record
exists.
