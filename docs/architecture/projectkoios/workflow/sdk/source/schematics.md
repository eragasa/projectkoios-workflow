# Historical `projectkoios.workflow.sdk.source` schematic

## Responsibility

The schematic records the replacement of the earlier execution-role hierarchy by the active Task-subclass architecture.

```mermaid
flowchart LR
    OLD[sdk.source<br/>AbstractTask and AbstractWorkflow]
    MT[projectkoios.tasks.base.Task]
    ST[sdk.task.Task<br/>mini CPN net and child mapping]
    WF[sdk.workflow.Workflow]

    OLD -. superseded .-> ST
    MT -->|nominal subclass| ST
    ST --> WF
```

No compatibility edge is provided from the old names. The historical path remains documentation evidence only and must not appear in the SDK distribution.
