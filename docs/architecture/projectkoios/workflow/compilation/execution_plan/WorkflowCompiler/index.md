# `WorkflowCompiler`

## Responsibility

`WorkflowCompiler` is the stateless compilation boundary from one immutable root
SDK `Workflow` to one complete `WorkflowExecutionPlanClosure`. It accepts exact
post-authoring implementation selections, one CPN execution profile, and one
compiler descriptor.

The compiler does not accept an existing `WorkflowExecutionPlan` in its
constructor. The plan is compilation output. `WorkflowCompiler` therefore has
no instance configuration or mutable state; `compile()` is a static operation.

Compilation closes deterministic Task occurrence order, ordinary-Task
flattening, separate child-Workflow plans, fragment composition, route-specific
implementation bindings, canonical flat CPN definitions, and compiler evidence.
It executes no owner code and performs no effect, persistence, scheduling,
dispatch, or run creation.
