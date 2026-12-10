# `projectkoios.workflow.sdk.workflow.child` schematics

## Responsibility

The schematic shows the durable parent-to-child lifecycle without embedding the child net.

```mermaid
sequenceDiagram
    participant P as Parent Workflow run
    participant C as Child creator
    participant S as Durable child registry
    participant W as Child Workflow run

    P->>C: command bound to Workflow content + child plan
    C->>S: retain command and creator evidence
    C->>W: create exact child plan run
    W-->>S: retain runtime relation
    S-->>P: observed relation
    W-->>S: retain terminal outcome and exports
    S-->>P: terminal delivery
    Note over P,S: Replay reuses retained relation and delivery
```

The child Workflow owns its own CPN definition and marking. The parent stores only the child `TaskContentIdentity`, exact plan identity, boundary-port admissions and exports, runtime correlation, and retained delivery evidence.
