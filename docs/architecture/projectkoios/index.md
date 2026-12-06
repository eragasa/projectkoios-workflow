# `projectkoios` namespace architecture

## Responsibility

The `projectkoios` architecture level defines dependency boundaries shared by Project Koios packages. In this repository it contains both Workflow orchestration and reusable Petri-net contracts without making Workflow the parent of scientific, ingestion, simulation, or application owners.

The reusable Petri-net boundary is [`projectkoios.petrinet`](petrinet/):

- `projectkoios.petrinet.cpn` owns the canonical closed CPN model;
- `projectkoios.petrinet.snakes` owns the optional restricted SNAKES adapter; and
- `projectkoios.workflow` consumes those packages while owning run state, scheduling, persistence, effects, restart, and replay.

Accepted external value types may become exact token colors or action-contract inputs without transferring their semantics to Workflow or Petri-net packages. Domain packages retain their own scientific and source authority.
