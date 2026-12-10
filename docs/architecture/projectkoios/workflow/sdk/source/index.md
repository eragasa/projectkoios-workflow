# Historical `projectkoios.workflow.sdk.source` proposal

> **Status:** superseded path proposal retained as architecture history. It is not an active package target or compatibility surface.

## Responsibility

This directory records the earlier proposal for a generic `sdk.source` package and `AbstractTask`/`AbstractWorkflow` execution-role hierarchy. That proposal was superseded before release by the source-mirrored `projectkoios.workflow.sdk.task` and `projectkoios.workflow.sdk.workflow` architecture.

The active model subclasses `projectkoios.tasks.base.Task`, gives each SDK Task an immutable mini CPN net and parent-local child Task mapping, places constructor and method mappings under `task.boundary`, and keeps separately running child Workflow contracts under `workflow.child`.

No implementation should create `projectkoios.workflow.sdk.source`, `task_workflow`, `AbstractTask`, or `AbstractWorkflow` compatibility aliases from this historical material.
