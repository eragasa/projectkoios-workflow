# `TaskDefinition` implementation

## Responsibility

Implement a closed immutable execution-role definition family rather than an extensible runtime record hierarchy or duplicate Task-domain model. Construction and decoding require exact variants, reject unknown subclasses, and require an exact external Task reference whenever the role executes a Mothership Task.

An atomic variant admits exactly one route and rejects fields owned by another
route or by Workflow composition. A Workflow variant admits composition and
child contracts and rejects atomic execution descriptors. Owner-specific Task
configuration remains behind opaque owner identities and deployment bindings; it does not widen the execution-role schema. Mothership Task objective, inputs, outputs, acceptance, non-goals, and graph fields are never copied into this definition.

Tests cover route ambiguity, definition-kind substitution, missing schemas,
workflow-cycle misuse, action identity drift, deterministic ordering, mapping
closure, and separation from runtime identities.
