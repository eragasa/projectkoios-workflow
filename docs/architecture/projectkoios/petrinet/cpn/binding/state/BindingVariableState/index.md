# `BindingVariableState` architecture

## Responsibility

`BindingVariableState` is the canonical immutable record for one CPN binding
assignment. It couples an exact `CpnBindingVariableName` with one exact
`CpnValue` and preserves that nominal pair inside an ordered `BindingState`.

The record does not own transition identity, assignment ordering, expression
evaluation, token selection, or Workflow correlation. It rejects malformed
mapping values before a trusted assignment exists.
