# `projectkoios.workflow` architecture

> **Status: provisional architecture iteration 2.** The implemented durable
> pure-action path remains prerelease evidence. The Task/Workflow composition
> model below is a candidate and authorizes no owner migration or release.

## Responsibility

`projectkoios.workflow` owns the generic CPN workflow control plane: SDK execution-role contracts, compilation, immutable execution-plan and deployment artifacts, run-scoped marking revisions, deterministic selection, reservation, Task execution coordination, durable occurrences and attempts, provider coordination, parent/child Workflow run correlation, replay, provenance, control-plane services, and read-only visualization. Reusable canonical CPN values and bounded firing semantics are supplied through `projectkoios.petrinet.cpn` and a selected backend.

The Mothership `projectkoios.tasks` family owns canonical Task semantics: objective, inputs, outputs, acceptance, non-goals, specialization meaning, and immutable Task assertions. The Workflow SDK subclasses the nominal Mothership Task root and adds only an immutable CPN fragment, constructor and method boundary declarations, parent-local Task composition, and the `Workflow` execution-boundary specialization. It does not copy those inherited semantic fields into a parallel Task model.

A parent Task may compose immutable child SDK Task declarations. Non-Workflow child fragments may be deterministically namespaced into the parent's flat CPN plan. A child whose exact nominal type is `Workflow` creates a distinct child Workflow run correlated to the parent invocation. Every executable net instance remains flat, so child Workflow topology is separately compiled rather than embedded in the parent CPN.

Canonical Task source and Workflow runtime execution remain separate even though the SDK uses nominal inheritance. Pure atomic routes execute through the SDK `Firer` boundary. Effectful routes require a separately reviewed durable lifecycle handler. Workflow child routes create and reconcile separate child Workflow runs. Actions, events, lifecycle commands, providers, handlers, and CPN transitions are not themselves Tasks merely by association.

Workflow does not own domain request semantics, scientific acceptance,
calculator formats, extraction correctness, owner payloads, provider-specific
resources, credentials, or publication decisions. Those remain with external
owners. Simulations' QE/VASP Task specialization and the typed experiments under
`ksdft2effmass/experiments/` are design evidence; they are not types to copy into
the generic SDK.

The current operator-selected candidate uses CPN as the sole executable process formalism. `projectkoios.petrinet.cpn` owns the backend-independent canonical model, while `projectkoios.petrinet.snakes` is the restricted candidate production adapter over `projectkoios-snakes`. Workflow owns plan association, deterministic selection, durable marking revisions, effects, restart, and replay; SNAKES owns ephemeral net semantics and cyclic firing. The native CPN implementation may remain only as an interchange validator and conformance oracle, not a competing production engine.

Reusable behaviors such as fan-out, approval, timers, external effects, retry, reconciliation, cancellation, child delivery, and iterative development review are modeled as flat validated net fragments—not parallel step or DAG runtimes. The [development runtime](runtime/development/) repeats occurrences of Mothership-owned Tasks without moving Task semantics or mutable status into Workflow.

## Architecture iteration

[Iteration 2](iteration-2.md) generalizes the first durable pure-action vertical
slice into a Task/Workflow composition model. Existing `pure-action` APIs and
evidence names remain unchanged until an explicit compatibility migration.
Architecture iteration 2 is not a package RC2 or compatibility promise.

## Open architecture questions

Exact SDK Task/Workflow class names and fields, the final canonical SNAKES codec, authority issuance, durable process supervision, cancellation propagation, terminal child delivery, storage technology, service-process separation, and worker dispatch direction remain unresolved. The child documents present testable candidates without authorizing dependency adoption, implementation migration, or release.
