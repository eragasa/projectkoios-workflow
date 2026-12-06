# `projectkoios.workflow.sdk.source` schematics

## Responsibility

```mermaid
classDiagram
    class MothershipTaskReference {
      +document identity
      +task identity
      +canonical digest
    }
    class AbstractTask {
      <<legacy-named nominal execution-role ABC>>
      +role identity
      +execution definition
    }
    class AtomicTask {
      +pure or effectful route
    }
    class AbstractWorkflow {
      +ordered execution-role instances
      +composition
      +child export contract
    }
    MothershipTaskReference --> AbstractTask : exact external reference
    AbstractTask <|-- AtomicTask
    AbstractTask <|-- AbstractWorkflow

    class TaskDefinition
    class WorkflowDefinition
    AbstractTask --> TaskDefinition : final construction
    AbstractWorkflow --> WorkflowDefinition : final construction
    WorkflowDefinition --|> TaskDefinition
```

A parent source composition stores execution-role projections with exact Mothership Task references where applicable. A Workflow source can occupy a parent role position, but its definition retains composition rather than an atomic execution route. Live owners end at immutable definition construction, and Mothership Task semantics are never copied.
