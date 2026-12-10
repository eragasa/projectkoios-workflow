# `projectkoios.workflow.compilation.execution_plan` architecture

## Responsibility

Planning compiles one immutable root SDK `Workflow` into a closed set of
`WorkflowExecutionPlan` records. It consumes `Task`, `Workflow`, `CpnFragment`,
boundary, connection, and export values directly. Ordinary nested Tasks are
flattened into the containing Workflow CPN; nested `Workflow` values remain
opaque parent boundaries and are compiled as separate plans.

The compiler first partitions every non-opaque `TaskMethodBoundary` by its
closed `TaskMethodRouteKind` enum value:

- `PURE` requires exactly one compatible pure `Firer` implementation selection;
- `EFFECTFUL` requires exactly one compatible effectful-method implementation
  selection; and
- any unknown route kind fails closed.

Selections are supplied explicitly after Task authoring. The compiler performs
no callable discovery, registry search, provider discovery, annotation
inspection, or action classification. It cannot substitute a pure implementation
for an effectful method or vice versa.

The resulting plan retains separate pure and effectful method bindings. Both
bindings preserve exact Task content identity, method-boundary identity,
parent-local task path, and compiled CPN transition association. Effectful
bindings additionally retain the exact immutable implementation descriptor and
manifest needed to construct later intents. They contain no executable object
and do not perform an effect.

Direct connections preserve exact-only port, payload, color-name, and color-
definition compatibility. Any semantic difference requires an explicitly
authored adapter Task.
