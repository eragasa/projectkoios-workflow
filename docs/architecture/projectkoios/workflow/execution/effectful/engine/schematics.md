# Effectful engine schematics

## Responsibility

This schematic records the durable ordering owned by the EEA-3 engine. Generic
Workflow history and the owner journal remain separate authorities, and no
transaction is claimed across them.

```mermaid
sequenceDiagram
    participant E as WorkflowEffectfulEngine
    participant R as RunHistoryRepository
    participant M as InputMaterializer
    participant H as TaskMethodHost
    participant C as Canonical CPN firer
    E->>R: load complete verified prefix
    E->>E: replay and schedule marking
    E->>R: append occurrence selected
    E->>M: materialize before attempt identity
    E->>H: prepare exact SDK intent
    E->>R: append intent linked
    R-->>E: direct APPENDED or non-new retention
    alt direct APPENDED
        E->>H: start retained intent once
        E->>R: append retained outcome linked
        alt SUCCEEDED
            E->>C: deterministic selected firing
            E->>R: append success committed
        else non-success
            E-->>E: pause without marking advance
        end
    else idempotent or readback
        E-->>E: wait without owner entry
    end
```

A restart at the committed intent-link position performs only retained-record
loading. It cannot infer owner non-entry and therefore cannot automatically call
`start` again.
