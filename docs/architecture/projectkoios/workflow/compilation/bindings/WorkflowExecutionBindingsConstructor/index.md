# `WorkflowExecutionBindingsConstructor`

## Responsibility

`WorkflowExecutionBindingsConstructor` proves that proposed Workflow-controlled
deployment records completely and exactly link the pure and child portions of a
compiled plan. It binds pure method semantics to exact pure environments and
child Workflow bindings to exact child deployments.

It does not bind or discover effectful hosts. It does not call implementations,
start parent or child Workflow runs, dispatch effects, persist intents, or
compensate for an incomplete semantic plan.
