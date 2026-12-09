# `projectkoios.workflow.compilation.planning` architecture

## Responsibility

Planning compiles one immutable root SDK `Workflow` into a closed set of
`WorkflowExecutionPlan` records. It consumes `Task`, `Workflow`, `CpnFragment`,
boundary, connection, and export values directly. Ordinary nested Tasks are
flattened into the containing Workflow's canonical CPN; nested `Workflow`
values remain opaque parent boundaries and are compiled as separate plans.

Pure method boundaries require exact owner-selected firer descriptors and
integration manifests. Effectful method boundaries are rejected until a durable
effect lifecycle is accepted. Direct connections preserve the SDK's exact-only
port and color compatibility rule; the compiler performs no coercion or inferred
adapter selection.

Planning performs no provider discovery, live binding, run creation, Task
invocation, effect execution, signature-derived topology, or reflective
auto-wiring.
