# `WorkflowEffectfulRunResultKind` implementation

## Responsibility

The string-backed enum contains exactly eight values: `SETTLED`, `PROGRESSED`,
`PAUSED`, `WAITING_FOR_OWNER_EVIDENCE`, `HISTORY_CONFLICT`,
`REPOSITORY_INDETERMINATE`, `INCOMPATIBLE`, and `TECHNICAL_ERROR`.

`WorkflowEffectfulRunResult.__post_init__` owns the corresponding closed field
partitions. Progress names a committed routing or success event. Settlement
names a retained settlement kind. Pause preserves exact owner outcome
classification. Waiting names an unresolved retained owner chain. The four
failure families carry compact technical evidence and never synthesize an owner
outcome.

```mermaid
flowchart LR
    K[WorkflowEffectfulRunResultKind] --> W[Workflow state]
    K --> O[Exact owner pause]
    K --> T[Technical failure families]
```
