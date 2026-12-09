# `projectkoios.workflow.sdk.task.Task` schematics

## Responsibility

```mermaid
classDiagram
    class MothershipTask {
      +task_id
      +title
      +objective
      +inputs
      +outputs
      +acceptance
      +non_goals
    }
    class Task {
      +CpnFragment fragment
      +TaskConstructorBoundary constructor_boundary
      +TaskMethodBoundary[] method_boundaries
      +Mapping tasks
      +TaskConnection[] connections
      +TaskExport[] exports
      +TaskContentIdentity identity
    }
    class Workflow {
      <<separate execution boundary>>
    }

    MothershipTask <|-- Task
    Task <|-- Workflow
```

Mothership owns inherited Task semantics. Workflow SDK owns only immutable CPN authoring, boundary declarations, parent-local composition, and the separate Workflow-boundary specialization.
