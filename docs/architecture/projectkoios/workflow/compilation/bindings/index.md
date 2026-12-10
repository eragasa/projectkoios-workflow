# `projectkoios.workflow.compilation.bindings` architecture

## Responsibility

The bindings module links an exact semantic plan to optional deployment details
that are still Workflow-controlled. The current bounded responsibility covers
pure firer deployment environments and separately deployed child Workflow
plans without modifying plan semantics.

Effectful method implementation selection is already closed in the semantic
plan. The actual host that consumes an effectful intent is owner- or
operator-controlled and is not added to `WorkflowExecutionBindings`. Workflow
must not claim ownership of that host, its scheduler, persistence, authority, or
recovery policy.

Binding is distinct from discovery and invocation. It accepts exact immutable
artifacts, performs no registry lookup, invokes no implementation, and cannot
substitute another pure implementation or child plan.
