# Effectful replay schematics

## Responsibility

This sequence shows that replay obtains only exact retained records and pure CPN
results. No possible-entry host method participates.

```mermaid
sequenceDiagram
    participant P as WorkflowEffectfulReplay
    participant S as WorkflowEffectfulScheduler
    participant L as OwnerRecordLoader
    participant C as Canonical CPN firer
    P->>S: observe reconstructed marking
    P->>C: refire retained routing evidence
    P->>L: load exact retained intent reference
    P->>L: load exact retained outcome reference
    P->>P: validate plan and SDK correlation
    P->>C: refire linked SUCCEEDED outcome
    P-->>P: return immutable replay state
```

A missing owner record terminates replay evidence availability. It never causes
owner invocation or an automatic replacement attempt.
