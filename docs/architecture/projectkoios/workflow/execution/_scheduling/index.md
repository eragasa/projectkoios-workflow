# `_scheduling` architecture

## Responsibility

`_scheduling` is the single private Workflow authority for canonical CPN
enablement and binding selection. It observes one immutable marking through the
canonical CPN services and returns a closed failure, settled, or selected
observation without firing a transition or classifying an owner outcome.
Selected observations carry the exact compiler route category.

Pure scheduling, effectful scheduling, deterministic development coordination,
and retained pure CPN replay delegate to this module. Route-specific wrappers
map its common observation to their public decision records; they do not repeat
enablement, empty-selection, selection-failure, or route-classification policy
and do not import the enabler or selector directly. The marking remains the only
scheduling truth; no queue, ready set, or fired-transition registry is
introduced.

The module owns no plan construction, persistence, payload authority, owner
host, effect invocation, settlement append, or worker lifecycle.
