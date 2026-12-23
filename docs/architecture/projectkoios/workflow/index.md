# `projectkoios.workflow` architecture

> **Status: provisional architecture iteration 2.** The implemented durable
> pure-action path remains prerelease evidence. The Task/Workflow composition
> and effectful-method model below authorize no owner migration or release.

## Responsibility

`projectkoios.workflow` owns reusable SDK contracts, canonical CPN composition,
deterministic plan construction, immutable occurrence correlation, route-aware
execution semantics, replay rules, and optional service adapters. It does not
require a Workflow-owned database, scheduler, worker fleet, authority issuer, or
effect executor for owners to author and compile Workflows.

Mothership `projectkoios.tasks` owns canonical Task semantics: objective,
inputs, outputs, acceptance, non-goals, specialization meaning, and immutable
Task assertions. The Workflow SDK subclasses that nominal Task root and adds
only an immutable CPN fragment, constructor and method boundaries, parent-local
Task composition, and the `Workflow` execution-boundary specialization.

Every ordinary Task method is classified first by the closed
`TaskMethodRouteKind` enum. `PURE` selects the existing deterministic SDK
`Firer` boundary. `EFFECTFUL` selects immutable implementation descriptors,
plan bindings, intents, outcomes, and deterministic admission/replay rules. A
nested `Workflow` remains a separately compiled child boundary rather than a
third enum member.

Workflow owns generic effectful declarations and correlation. Owner repositories
retain domain operation semantics and atomicity. A consuming host owns effect
execution, persistence, scheduling, operational authority, and recovery. There
is no generic `Action` or `ExternalAction` root; dispatch, observation,
reconciliation, and cancellation are lifecycle operations around one effectful
method occurrence.

A parent Task may compose immutable child SDK Task declarations. Ordinary child
fragments may be deterministically namespaced into the parent's flat CPN plan.
A child whose exact nominal type is `Workflow` receives a distinct plan and run
correlated to the parent invocation. Child topology is not embedded in the
parent CPN.

The current operator-selected candidate uses CPN as the sole executable process
formalism. `projectkoios.petrinet.cpn` owns the backend-independent canonical
model, while `projectkoios.petrinet.snakes` is the restricted candidate
production adapter over `projectkoios-snakes`. Workflow owns plan association
and canonical execution semantics; SNAKES owns ephemeral net semantics and
cyclic firing. Live SNAKES objects never cross the SDK or persistence boundary.
The native CPN implementation may remain an interchange validator and
conformance oracle, not a competing production engine.

Restricted-profile regressions, repository-map registration, maintained release
policy, exact dependency pinning, packaging review, and owner parity remain
mandatory before production reliance on `projectkoios-snakes`. Nothing in the
effectful-route architecture changes or relaxes those gates.

Workflow does not own domain request semantics, scientific acceptance,
calculator formats, extraction correctness, owner payloads, provider-specific
resources, credentials, or publication decisions. Passing Workflow tests is
software-verification evidence only.

The current tree includes the EEA-2 effectful execution boundary under
[`projectkoios.workflow.execution.effectful`](execution/effectful/). It owns
semantic keys, compact generic history, exact effectful-only plan admission,
one-observation scheduling classification, and nominal ports. The shared
private kernel observes canonical enablement and selection, but no effectful run
engine fires or invokes an owner. The
[`projectkoios.workflow.execution` architecture](execution/) records the
separation from pure execution and the exact current evidence boundary.
