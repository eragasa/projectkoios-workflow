# `BindingState` architecture

## Responsibility

`BindingState` is the canonical immutable CPN-owned representation of one exact
selected transition binding. It carries a `CpnTransitionName` and an ordered
tuple of `BindingVariableState` assignments.

The record preserves the declared variable order because order participates in
the selected binding's semantics and downstream deterministic identities. It
rejects duplicate names and provides exact conversion to and from `CpnBinding`.
Workflow may consume the record but may not redefine it.
