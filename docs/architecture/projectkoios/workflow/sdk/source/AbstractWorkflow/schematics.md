# Historical `AbstractWorkflow` schematic

## Responsibility

```mermaid
flowchart TD
    AW[AbstractWorkflow proposal]
    MT[projectkoios.tasks.base.Task]
    ST[sdk.task.Task]
    W[sdk.workflow.Workflow]
    C[Immutable child Task composition]

    AW -. superseded .-> W
    MT -->|nominal subclass| ST
    ST --> W
    C --> W
```

The historical name has no compatibility edge. Active source and documentation use `projectkoios.workflow.sdk.workflow.Workflow` directly.
