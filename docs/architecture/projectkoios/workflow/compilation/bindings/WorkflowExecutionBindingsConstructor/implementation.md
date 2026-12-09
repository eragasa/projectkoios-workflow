# `WorkflowExecutionBindingsConstructor` implementation

## Responsibility

Expose linking as a deterministic typed operation over exact plan and deployment
snapshots. Resolve any catalogs outside construction and pass complete immutable
records rather than lookup queries.

Validate exact plan identity, canonical order, unique pure coverage, unique child
coverage, manifest and implementation preservation, environment values, child
plan identity, and transitive child binding closure. Missing, extra, reordered,
mutable, identity-colliding, substituted, or child-incompatible records fail
closed.

Ignore no required effectful deployment records because the architecture defines
none. Effectful semantic bindings remain in the plan and later construct intents
for an owner-controlled host outside `WorkflowExecutionBindings`.
