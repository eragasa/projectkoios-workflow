# `projectkoios.petrinet.cpn.binding.state` architecture

## Responsibility

The `state` module owns the canonical typed-record representation of one exact
CPN transition binding. `BindingVariableState` represents one variable/value
assignment. `BindingState` represents the transition and complete ordered
assignment tuple.

The representation is suitable for core JSON serialization and deterministic
content preimages. It preserves definition-declared order and rejects duplicate
variable names. It is not a Workflow event, scheduler record, or persistence
snapshot.
