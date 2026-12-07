# `projectkoios.workflow.compilation.definitions` schematics

## Responsibility

```mermaid
classDiagram
    class MothershipTaskReference {
      +document identity
      +task identity
      +canonical digest
    }
    class TaskDefinition {
      +execution-role identity
      +definition kind
      +contract version
    }
    class AtomicTaskDefinition {
      +pure or effectful route descriptor
    }
    class WorkflowDefinition {
      +ordered execution-role instances
      +composition
      +input/export contracts
    }
    MothershipTaskReference --> TaskDefinition : exact external reference
    TaskDefinition <|-- AtomicTaskDefinition
    TaskDefinition <|-- WorkflowDefinition

    class WorkflowExecutionPlanConstructor
    TaskDefinition --> WorkflowExecutionPlanConstructor
```

Execution-definition equality is structural and content-bound. A Mothership Task revision change produces another exact external reference and therefore another execution-definition identity rather than mutating retained state.
