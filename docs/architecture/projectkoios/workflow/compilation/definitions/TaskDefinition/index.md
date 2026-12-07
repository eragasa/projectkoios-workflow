# `TaskDefinition`

## Responsibility

`TaskDefinition` is the legacy candidate name for one immutable Workflow execution-role projection. It is not a second canonical Task model. When work is defined by `projectkoios.tasks`, it binds an exact Mothership Task document identity, version, task identity, and canonical digest while retaining only Workflow-owned execution contracts and routes.

The projection must not copy or redefine the Mothership Task objective, inputs, outputs, acceptance, non-goals, specialization meaning, or graph assertions.

Atomic execution-role definitions name one pure firer or effect lifecycle route. `WorkflowDefinition` is the composite execution specialization and is therefore valid in a parent role position. Projection identity is distinct from the referenced Mothership Task and from run-scoped invocation, occurrence, attempt, and result identities.
