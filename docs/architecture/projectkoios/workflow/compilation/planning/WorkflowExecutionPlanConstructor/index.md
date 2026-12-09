# `WorkflowExecutionPlanConstructor`

## Responsibility

`WorkflowTaskPlanCompiler.compile()` closes one root SDK `Workflow` and its
reachable immutable Task graph into an execution-plan closure. It is
authoritative for deterministic occurrence order, ordinary-Task flattening,
separate child-Workflow plan closure, fragment composition, flat parent CPN
lowering, and pure implementation-selection completeness.

It does not discover source values or providers, execute Tasks, create child
Workflow runs, inline child Workflow graphs, or compile effectful methods.
Callers supply already resolved immutable source and integration records.
