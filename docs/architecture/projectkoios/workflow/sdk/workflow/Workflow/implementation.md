# `projectkoios.workflow.sdk.workflow.Workflow` implementation

## Responsibility

Implement `Workflow` as the sole nominal SDK `Task` specialization. It inherits the frozen child Task mapping, CPN fragment, constructor boundary, method boundaries, connections, and exports. Its nominal type states that the Task is compiled and persisted as a separate Workflow execution boundary. The complete composition must be closed before content identity is derived.

Validation rejects cycles, recursive containment, ambiguous exports, duplicate child identities, missing child inputs, undeclared exits, and endpoint collisions. Owner-local declaration order is normalized only through explicit canonical ordering rules. Direct connections require exact semantic contracts and CPN colors; mismatches require explicit adapter Tasks.

Compilation converts non-Workflow child fragments into deterministically namespaced portions of the parent flat CPN definition. Child Workflow declarations instead become hierarchical child-plan bindings. The compiler and runtime may not retain the Python Workflow instance, bound methods, or live child objects.

The exact source declaration mechanism remains reviewable, but it must not require arbitrary runtime imports, metaclass registries, caller-global evaluation, or persistence of executable callables.
