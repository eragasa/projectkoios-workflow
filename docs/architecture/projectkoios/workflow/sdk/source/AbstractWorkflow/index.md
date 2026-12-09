# Historical `AbstractWorkflow` proposal

> **Status:** superseded before release; not an accepted public name.

## Responsibility

`AbstractWorkflow` was the earlier composite execution-role specialization of `AbstractTask`. The active architecture defines `projectkoios.workflow.sdk.workflow.Workflow` as a nominal subclass of the SDK Task specialization and transitively of `projectkoios.tasks.base.Task`.

The active Workflow owns immutable child Task composition and a mini CPN boundary but no runtime state. This historical document does not authorize an `AbstractWorkflow` alias or a `sdk.source` package.
