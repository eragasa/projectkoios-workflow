# Historical `AbstractTask` proposal

> **Status:** superseded before release; not an accepted public name.

## Responsibility

`AbstractTask` was an earlier name for a Workflow execution-role projection that referenced a separate Mothership Task. The active architecture instead defines `projectkoios.workflow.sdk.task.Task` as a nominal subclass of `projectkoios.tasks.base.Task` and adds a bounded immutable CPN fragment.

This document is retained only to explain prior review evidence. New source, tests, documentation, and imports must use the active `sdk.task` hierarchy and must not introduce an alias for `AbstractTask`.
