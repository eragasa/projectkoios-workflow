# `projectkoios.workflow.compilation` architecture

## Responsibility

Compilation converts immutable SDK Task and Workflow values into complete
content-addressed execution-plan closures. It prevents mutable owners, live
implementations, hosts, repositories, and runtime objects from entering
declarative state.

A Workflow compiles to one flat canonical CPN plan. Every non-opaque Task method
is partitioned by `TaskMethodRouteKind`: pure methods bind exact `Firer`
selections, and effectful methods bind exact immutable effectful-method
implementation selections. Nested Workflows retain exact references to
separately compiled child plans; their topology is never flattened into the
parent net.

Compilation performs no registry discovery, provider discovery, effect
execution, persistence, dispatch, scheduling, run creation, or authority
admission. It accepts already resolved immutable selections and either returns a
complete closure or fails closed.
