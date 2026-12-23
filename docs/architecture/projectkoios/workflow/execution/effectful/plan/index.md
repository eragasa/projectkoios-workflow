# `projectkoios.workflow.execution.effectful.plan` architecture

## Responsibility

The `plan` module owns EEA-2 admission of one compiler-emitted effectful-only
root plan. Admission preserves the exact closure, declared root plan, compiled
CPN definition, execution profile, terminal places, and compiler-owned effectful
binding objects.

The first slice requires at least one effectful binding and rejects pure Task
bindings and child Workflow bindings. Internal unbound transitions remain
routing transitions. The admitted view contains no host, repository, payload,
capability, credential, path, registry, or executable owner object.

Plan admission does not schedule, fire, invoke an owner, or persist history.
