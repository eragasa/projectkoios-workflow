# `projectkoios.workflow` architecture

> **Status: provisional architecture iteration 2.** The implemented durable
> pure-action path remains prerelease evidence. The Task/Workflow composition
> model below is a candidate and authorizes no owner migration or release.

## Responsibility

`projectkoios.workflow` owns the generic CPN workflow platform: SDK execution-role contracts, compilation, immutable execution-plan and deployment artifacts, validation, markings, enablement, deterministic selection, reservation, Task execution coordination, pure firing, durable occurrences and attempts, provider coordination, parent/child Workflow run correlation, replay, provenance, control-plane services, and read-only visualization.

The Mothership `projectkoios.tasks` family owns canonical Task semantics: objective, inputs, outputs, acceptance, non-goals, specialization meaning, and immutable Task graph assertions. Workflow retains an exact Mothership Task revision reference when that family supplies the work definition; it does not copy or redefine those fields.

A parent Workflow addresses work through Workflow-local executable role and binding projections. A Workflow-backed role creates a distinct child Workflow run correlated to the referenced Mothership Task and parent invocation. Every executable net instance remains flat, so child topology is separately compiled rather than embedded in the parent CPN.

Canonical Task definition and Workflow execution projection are separate. Workflow-local immutable definitions retain only execution identities, contracts, routes, composition, and exact external Task references. Pure atomic routes execute through the SDK `Firer` boundary. Effectful routes require a separately reviewed lifecycle handler. Workflow-backed routes create and reconcile child Workflow runs.
Actions, events, lifecycle commands, providers, handlers, and CPN transitions
are not themselves Tasks merely by association.

Workflow does not own domain request semantics, scientific acceptance,
calculator formats, extraction correctness, owner payloads, provider-specific
resources, credentials, or publication decisions. Those remain with external
owners. Simulations' QE/VASP Task specialization and the typed experiments under
`ksdft2effmass/experiments/` are design evidence; they are not types to copy into
the generic SDK.

The current operator-selected candidate uses CPN as the sole executable process formalism and the restricted `projectkoios-snakes` adapter as the candidate production firing engine. Workflow owns canonical definitions, deterministic selection, durable markings, effects, restart, and replay; SNAKES owns ephemeral net semantics and cyclic firing. The native CPN package may remain only as an interchange validator and conformance oracle, not a competing production engine.

Reusable behaviors such as fan-out, approval, timers, external effects, retry, reconciliation, cancellation, child delivery, and iterative development review are modeled as flat validated net fragments—not parallel step or DAG runtimes. The [development runtime](runtime/development/) repeats occurrences of Mothership-owned Tasks without moving Task semantics or mutable status into Workflow.

## Architecture iteration

[Iteration 2](iteration-2.md) generalizes the first durable pure-action vertical
slice into a Task/Workflow composition model. Existing `pure-action` APIs and
evidence names remain unchanged until an explicit compatibility migration.
Architecture iteration 2 is not a package RC2 or compatibility promise.

## Open architecture questions

Exact SDK Task/Workflow class names and fields, the final canonical SNAKES codec, authority issuance, durable process supervision, cancellation propagation, terminal child delivery, storage technology, service-process separation, and worker dispatch direction remain unresolved. The child documents present testable candidates without authorizing dependency adoption, implementation migration, or release.
