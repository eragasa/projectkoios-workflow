# `WorkflowExecutionBindings` implementation

## Responsibility

Represent bindings as frozen, canonically serialized records. A pure deployment
retains the exact plan binding, integration manifest, firer operation,
implementation revision, deployment, and worker environment. A child deployment
retains the exact child-plan binding, child plan, child execution bindings,
deployment, and environment.

Construction validates exact coverage and prevents semantic substitution. It
rejects missing, duplicate, extra, reordered, stale, or mismatched pure and
child records. Already compiled plans remain byte-identical before and after
linking.

Effectful method bindings are intentionally absent. Their immutable descriptor
and manifest are already closed by the plan; an owner-controlled host consumes
later intents under separate policy. Workflow does not persist an opaque host
handle or claim that host availability changes plan semantics.
