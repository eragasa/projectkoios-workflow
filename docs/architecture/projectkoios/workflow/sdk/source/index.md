# `projectkoios.workflow.sdk.source` architecture

> **Status: iteration-2 target; not part of SDK `0.1.0a1`.**

## Responsibility

The source module defines the nominal external authoring language from which immutable Workflow execution-role projections are constructed. It consumes exact Mothership Task references where applicable and does not own generic Task semantics. `AbstractTask` and related names are legacy candidates for execution roles, not a second `projectkoios.tasks` family.

A Workflow role declares an immutable ordered composition of execution-role instances. An atomic role declares exactly one pure or effectful execution route. A workflow-backed role is represented by a Workflow execution definition and creates a distinct child Workflow run when invoked by a parent.

Source owners execute nothing during compilation. Final non-overridable base
properties lower owner declarations to closed frozen execution definitions, so concrete owners do not invent serialized schemas, copy Mothership objective/inputs/outputs/acceptance/non-goals, or retain live behavior in plans.

The existing document names `AbstractTask` and `AbstractWorkflow` are
provisional architecture names. Exact future SDK symbols remain gated on owner
evidence and compatibility review.
