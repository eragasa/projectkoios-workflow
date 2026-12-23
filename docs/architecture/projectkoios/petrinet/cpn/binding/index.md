# `projectkoios.petrinet.cpn.binding` architecture

## Responsibility

`projectkoios.petrinet.cpn.binding` owns canonical CPN binding declarations and
their deterministic serialized state. A binding preserves the transition's
declared variable order and exact immutable CPN values; it does not infer
lexical ordering or Workflow execution policy.

Workflow consumes this package's `BindingState` when deriving effectful binding
keys. The CPN package remains the semantic owner, preventing Workflow from
creating a duplicate binding representation or engine-specific identity.

The package does not schedule transitions, select bindings, fire a net, or own
Workflow occurrence and attempt identities.
