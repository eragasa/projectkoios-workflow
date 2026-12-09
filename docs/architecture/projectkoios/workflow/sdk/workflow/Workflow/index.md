# `projectkoios.workflow.sdk.workflow.Workflow` architecture

> **Status:** working public name for an unreleased candidate.

## Responsibility

`Workflow` is the composite specialization of `projectkoios.workflow.sdk.task.Task`. It therefore remains a Mothership Task specialization and exposes the same immutable mini-net entry and exit boundary, while its internal source definition is an acyclic composition of child Tasks.

The Workflow constructor binds parent entry arguments and the inherited named child Task mapping. Workflow exit methods return immutable typed references backed by explicit child-export or parent-local CPN mappings. A Workflow source object never represents a running Workflow and owns no mutable marking or service authority.

When a Workflow appears as a child Task, it is compiled as a separate execution plan and creates a separate child run. Its internal topology is not copied into the parent plan.
