# `WorkflowExecutionBindings`

## Responsibility

`WorkflowExecutionBindings` is the immutable optional deployment linkage for one
exact Workflow plan. It records complete ordered correspondence between
plan-selected pure firer bindings and pure worker environments, plus exact child
Workflow plan deployments.

It does not bind effectful hosts. Effectful method descriptors and selections
are semantic plan content, while host execution, storage, scheduling, authority,
and recovery are outside Workflow library responsibility. An effectful intent
may reference its exact semantic plan binding without adding host details to the
plan or this deployment artifact.

Changing a pure deployment environment or child deployment creates another
bindings artifact. Changing a selected method implementation, output mapping,
Task boundary, or child target requires another semantic plan.
