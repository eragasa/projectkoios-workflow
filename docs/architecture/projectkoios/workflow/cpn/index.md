# `projectkoios.workflow.cpn` architecture

## Responsibility

`projectkoios.workflow.cpn` owns Workflow-specific CPN composition and the orchestration-facing boundary that selects one firing backend. Reusable canonical CPN values now belong to [`projectkoios.petrinet.cpn`](../../petrinet/cpn/), and the restricted SNAKES adapter belongs to [`projectkoios.petrinet.snakes`](../../petrinet/snakes/).

Workflow retains run identity, deterministic binding selection policy, durable marking revisions, firing history, effects, restart, and replay. The selected backend owns only bounded enablement and firing semantics for one canonical operation.

The [`composition`](composition/) package remains Workflow-specific because it combines Workflow fragments and provenance into a flat canonical `ColoredPetriNetDefinition`. The old `projectkoios.workflow.cpn.kernel` architecture is superseded by the reusable `projectkoios.petrinet.cpn` boundary.
