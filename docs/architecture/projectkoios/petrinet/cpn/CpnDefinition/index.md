# `CpnDefinition`

> **Proposed source:** `projectkoios.petrinet.cpn.definitions.CpnDefinition`

## Responsibility

`CpnDefinition` is the immutable flat executable CPN IR. It contains closed color sets, places, transitions, variables, arcs, guards, inscriptions, priority, selection policy, and an owner-scoped `CpnDefinitionIdentifier`. The current migration baseline has no place-capacity field.

It contains no fragment hierarchy, domain adapter, provider, executable, authority, runtime state, or Python expression string. Fragment provenance is retained separately as composition evidence.
