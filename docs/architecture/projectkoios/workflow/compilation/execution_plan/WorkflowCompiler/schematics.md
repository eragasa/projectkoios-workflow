# `WorkflowCompiler` schematic

## Responsibility

```mermaid
flowchart TD
    W[Immutable root Workflow]
    S[Exact implementation selections]
    P[CPN execution profile]
    D[Compiler descriptor]
    C[WorkflowCompiler.compile]
    V[Validate source, routes, selections, and composition]
    F[Compose canonical flat CPN definitions]
    B[Construct semantic plan bindings]
    O[Complete WorkflowExecutionPlanClosure]
    E[Closed validation error]

    W --> C
    S --> C
    P --> C
    D --> C
    C --> V
    V -->|valid| F
    F --> B
    B --> O
    V -->|invalid| E
```

The plan flows out of the compiler. Existing plans belong to runtime consumers
or validators and are never constructor inputs to `WorkflowCompiler`.
