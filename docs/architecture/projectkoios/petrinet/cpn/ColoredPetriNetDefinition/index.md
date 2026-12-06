# `ColoredPetriNetDefinition`

> **Proposed source:** `projectkoios.petrinet.cpn.ColoredPetriNetDefinition`

## Responsibility

`ColoredPetriNetDefinition` is the immutable flat executable CPN IR. It contains closed color sets, places, transitions, variables, arcs, guards, inscriptions, priority, and selection-policy identity. The current compatibility-preserving model has no place-capacity field.

It contains no fragment hierarchy, domain adapter, provider, executable, authority, runtime state, or Python expression string. Fragment provenance is retained separately as composition evidence.
