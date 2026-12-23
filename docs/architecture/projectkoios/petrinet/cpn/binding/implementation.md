# `projectkoios.petrinet.cpn.binding` implementation

## Responsibility

The package contains variable-name declarations and `state.py`. `BindingState`
and `BindingVariableState` are frozen, slotted, keyword-only
`BaseTypedRecord` values. The retained `binding_state()` function provides the
preexisting mapping compatibility surface by delegating to `BindingState`.

```mermaid
flowchart TD
    LIVE[CpnBinding]
    FROM[BindingState.from_binding]
    RECORD[BindingState]
    TO[BindingState.to_binding]
    REBUILT[CpnBinding]

    LIVE --> FROM
    FROM --> RECORD
    RECORD --> TO
    TO --> REBUILT
```

Construction validates exact nominal fields and unique variable names. Mapping
decode fails closed on unknown fields or malformed assignment values.
