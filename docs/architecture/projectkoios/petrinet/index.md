# `projectkoios.petrinet` architecture

## Responsibility

`projectkoios.petrinet` is the Project Koios namespace for reusable Petri-net contracts and runtime adapters that are independent of Workflow scheduling and scientific owner semantics.

The namespace separates two sibling responsibilities:

- [`projectkoios.petrinet.cpn`](cpn/) owns the canonical closed colored-Petri-net model, including immutable definitions, markings, bindings, firing evidence, validation, and the bounded native conformance oracle.
- [`projectkoios.petrinet.snakes`](snakes/) adapts canonical Project Koios Petri-net values to the general-purpose third-party SNAKES runtime and projects SNAKES results back to canonical values.

SNAKES is a general Petri-net library rather than a CPN-specific package. Its `snakes.nets.PetriNet` class represents both low-level P/T nets and high-level colored nets through places, token values, arc annotations, guards, and markings. For that reason the SNAKES adapter is a sibling of `cpn`, not a child of it.

Workflow consumes these packages but continues to own run identity, deterministic scheduling, durable history, persistence, external effects, restart, and replay. Petri-net packages do not own Task semantics, scientific authority, repositories, Pi sessions, or protected-operation authorization.
