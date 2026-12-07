# `projectkoios.petrinet.snakes.cpn` schematics

## Responsibility

The conversion boundary reads operation-local SNAKES substitutions and markings and creates canonical CPN bindings, firing audits, and place markings. Conversion never persists or exposes a live SNAKES object.

```mermaid
classDiagram
    class SnakesModeToCpnBindingConverter {
        <<final>>
        +enumerate(definition, constructed)
    }
    class SnakesFiringToCpnConverter {
        <<final>>
        +select_mode(...)
        +prepare_fire(...)
        +convert_audit(...)
        +convert_successor_places(...)
    }
    class CpnBinding {
        <<canonical>>
    }
    class CpnFiringAudit {
        <<canonical>>
    }
    class CpnPlaceMarking {
        <<canonical>>
    }

    SnakesModeToCpnBindingConverter --> CpnBinding : creates
    SnakesFiringToCpnConverter --> CpnFiringAudit : creates
    SnakesFiringToCpnConverter --> CpnPlaceMarking : creates
```

The converters are concrete policy owners for the reviewed experimental profile rather than interchangeable plugin boundaries.
