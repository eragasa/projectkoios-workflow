# `projectkoios.workflow.sdk.task.Task` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`Task` is the Workflow SDK subclass of `projectkoios.tasks.base.Task`. It inherits canonical Mothership Task semantics and adds immutable Workflow authoring state:

- one `CpnFragment`;
- one `TaskConstructorBoundary`;
- a canonically ordered tuple of `TaskMethodBoundary` declarations;
- a parent-local immutable mapping of child names to SDK `Task` values;
- parent-local `TaskConnection` and `TaskExport` composition records;
- one content-derived `TaskContentIdentity`.

A Task is an immutable source value, not persisted runtime state. Empty `tasks` means leaf; nonempty `tasks` means composite. Leaf and composite are structural forms of the same concrete class.

Boundary declarations do not contain supplied values or invocations. Connections and exports are separate composition records. Runtime invocation, occurrence, attempt, result, child-run, and run identities remain outside the Task source identity.

`Workflow(Task)` is the only SDK specialization. Its nominal type means that the Task is compiled and persisted as a separate Workflow execution boundary.
