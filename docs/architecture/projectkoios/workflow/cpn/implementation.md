# `projectkoios.workflow.cpn` implementation

## Responsibility

Implement production firing through the restricted [SNAKES adapter](snakes/). Preserve closed colors, token multiplicity, identified token occurrences, consume/read/inhibit arcs, restricted guards, capacity, deterministic complete enablement, explicit Workflow selection, and identity-closed firing.

Retain `projectkoios.workflow.petrinet.colored` only for canonical-model validation and bounded conformance comparison until the SNAKES adapter proves parity. Do not add new production scheduling or effect behavior to the native kernel, and do not expose SNAKES objects through immutable Workflow contracts.
