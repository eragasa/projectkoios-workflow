# `WorkflowExecutionBindingsConstructor` schematic

## Responsibility

```mermaid
flowchart TD
    I[Exact plan and proposed Workflow deployments]
    M[Validate plan identity, membership, and order]
    P[Validate pure semantic preservation]
    C[Validate child-plan deployment closure]
    O[Complete WorkflowExecutionBindings or closed error]
    E[Effectful semantic plan bindings]
    H[Owner-controlled host]

    I --> M --> P --> C --> O
    E -. excluded from Workflow deployment linking .-> H
```

The constructor links only Workflow-controlled pure and child deployment state.
Effectful host selection and execution remain outside the artifact.
