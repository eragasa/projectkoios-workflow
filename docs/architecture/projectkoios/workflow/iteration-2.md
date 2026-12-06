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

The second iteration treats Task as the parent-visible unit of work and Workflow
as a composite Task. A parent contains Task instances only. When one Task is
backed by a Workflow, runtime creates a distinct child Workflow run correlated
to both the parent Task invocation and one logical Task occurrence; it does not
embed the child CPN in the parent run. Retries preserve that occurrence and its
preallocated child target, while recurrence creates a new occurrence and target.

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

Execution is separate from retained Task definition. A pure atomic Task uses the
validated SDK `Firer` boundary and the existing durable pure-action runtime. An
effectful Task uses a separately accepted lifecycle handler. A workflow-backed
Task creates and reconciles a child Workflow run. Its experimental creation coordinator
lives under `projectkoios.workflow.execution`; immutable contracts remain under
`runtime`, and atomic adapters remain under `persistence`. The coordinator
retains an exact dispatch before invoking a nominal creator and uses a distinct
registry observer for no-create reconciliation. Actions, events, lifecycle
commands, and CPN transitions are not reclassified as Tasks merely because they
occur inside a Workflow.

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
