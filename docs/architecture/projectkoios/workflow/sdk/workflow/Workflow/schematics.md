# `projectkoios.workflow.sdk.workflow.Workflow` schematics

## Responsibility

```mermaid
flowchart TD
    E[Workflow constructor entry]
    W[Immutable Workflow Task]
    A[Atomic child Tasks]
    C[Child Workflows]
    X[Workflow exit methods]
    F[Parent flat CPN definition]
    B[Separate child-plan bindings]

    E --> W
    A --> W
    C --> W
    W --> X
    A --> F
    W --> F
    C --> B
```

Atomic child fragments may contribute to the parent flat net. Child Workflow topology remains behind a separate plan binding and run boundary.
