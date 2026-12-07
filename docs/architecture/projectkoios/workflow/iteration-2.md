# Workflow architecture iteration 2

## Responsibility

This record marks the second architecture iteration of
`projectkoios-workflow`. It is an architecture revision marker, not a package
version, release candidate, compatibility promise, migration authorization, or
release tag.

## Iteration 1 evidence

The first iteration established a standalone pure-firing SDK boundary and one
real-owner durable vertical slice. It proved exact selected-binding request
construction, authoritative source resolution, owner invocation, opaque result
admission, pure CPN firing, atomic durable commit, and bounded owner-independent
replay. Its implementation and evidence continue to use the term `pure action`.

That iteration did not establish a reusable parent/child composition model, a
supported Task abstraction, effectful execution, complete plan/profile closure,
or broad owner adoption.

## Iteration 2 direction

All iteration 2 records use the canonical
[Workflow nomenclature](../../../contracts/workflow-nomenclature.md).

The second iteration consumes Mothership Tasks as the parent-visible definitions of work and projects them into Workflow-owned execution roles. Workflow does not own a second Task semantic family. A parent composition contains execution-role projections with exact external Task references where applicable. When one role is backed by a Workflow, runtime creates a distinct child Workflow run correlated to both the referenced Task invocation and one logical occurrence; it does not embed the child CPN in the parent run. Retries preserve that occurrence and its preallocated child target, while recurrence creates a new occurrence and target.

Owner evidence shapes this direction:

- Simulations keeps one calculator-neutral SCF lifecycle while
  `QePwDftScfTask` and `VaspPwDftScfTask` specialize the common
  `PwDftScfHandlerTask` correlation and use separate handlers.
- Ingestion at clean immutable revision
  `df29924c72722fbd2eaef524ba8415cdb31c894f` supplies deterministic pure Page
  Projection A and enrichment B stages, opaque provenance-rich identities, an
  atomic effectful publication lifecycle, a query that is not a Task, and no
  natural child Workflow route.

Simulations and Ingestion are the structurally independent two-owner gate for
the common contract. KSD retained-run inventory is optional provisional evidence
only and is not an iteration-2 gate.

Execution is separate from the retained Mothership Task definition. Workflow-local definitions are execution projections and must not copy objective, inputs, outputs, acceptance, non-goals, or graph semantics. A pure atomic route uses the validated SDK `Firer` boundary and the existing durable pure-action runtime. An effectful route uses a separately reviewed lifecycle handler. A workflow-backed route creates and reconciles a child Workflow run. Its experimental creation coordinator
lives under `projectkoios.workflow.execution`; immutable contracts remain under
`runtime`, and atomic adapters remain under `persistence`. The coordinator
retains an exact dispatch before invoking a nominal creator and uses a distinct
registry observer for no-create reconciliation. Actions, events, lifecycle commands, and CPN transitions are not reclassified as Tasks merely because they occur inside a Workflow.

The architecture phase now selects `projectkoios-snakes` as the candidate authoritative CPN firing engine beneath Workflow's durable control plane. Workflow retains canonical definitions, deterministic binding selection, run state, effects, restart, and replay. Live SNAKES objects are ephemeral and never persisted. The native CPN package is limited to canonical interchange validation and conformance comparison during migration.

A first general cyclic use case coordinates Mothership-owned architecture, implementation, and review Tasks. The Mothership graph remains immutable, acyclic, and non-executable; Workflow creates repeated phase occurrences and routes technical review outcomes through a SNAKES net until architecture evidence, production slices, refactoring, and required human gates satisfy the terminal predicate.

## Compatibility direction

Existing `0.1.0a1` SDK records, canonical bytes, identity domains, and
`ExperimentalWorkflowPureAction*` evidence remain unchanged until an explicit
compatibility migration is accepted. Iteration 2 architecture may use the term
`pure Task execution` for the successor abstraction, but it does not rename
implemented APIs or claim that `Task` and `Workflow` are already public SDK
classes.

Owner adoption begins through adapters. The clean-pinned Simulations and
Ingestion inventories open common-contract review/freeze, not implementation or
adoption. Direct inheritance from future nominal SDK ABCs is considered only
after both owners review the drafted contract and their later adapters prove
compatible semantics and dependency direction. SDK `0.1.0a1` remains unchanged.
