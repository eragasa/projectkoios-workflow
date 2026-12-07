# `projectkoios.petrinet.snakes.cpn` implementation

## Responsibility

Implement the conversion boundary in `projectkoios.petrinet.snakes.cpn.conversion`. The module converts only validated, adapter-owned wrappers and exact SNAKES substitutions into canonical CPN records. Unknown wrappers, origins, coordinates, or multiplicities fail closed.

```mermaid
sequenceDiagram
    participant E as SnakesExecutionEngine
    participant M as SnakesModeToCpnBindingConverter
    participant F as SnakesFiringToCpnConverter
    participant S as Ephemeral SNAKES net
    participant C as Canonical CPN records

    E->>M: enumerate(definition, constructed net)
    M->>S: read Transition.modes()
    M-->>C: CpnBinding values
    E->>F: select and convert firing
    F->>S: read selected wrappers and fired marking
    F-->>C: CpnFiringAudit and CpnPlaceMarking values
```

`SnakesModeToCpnBindingConverter` retains the exact SNAKES substitution only for the current operation while producing a closed canonical binding. `SnakesFiringToCpnConverter` converts consumed, read, inhibitor, produced-token, and successor-place information. Adapter-owned predecessor and produced origins keep equal lexical occurrence keys structurally distinct.

The subpackage initializer contains documentation only. Production callers import from the owning `conversion` module, so adding this package must not create an aggregated export surface.
