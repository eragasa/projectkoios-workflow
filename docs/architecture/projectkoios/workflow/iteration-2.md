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

That iteration did not establish a reusable parent/child composition model, a supported Task abstraction, route-aware effectful compilation, complete plan/profile closure, or broad owner adoption.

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

Execution is separate from the retained Mothership Task definition. Workflow-local definitions must not copy objective, inputs, outputs, acceptance, non-goals, or graph semantics. Each Task method begins with the closed `TaskMethodRouteKind` enum. A `PURE` method uses the validated SDK `Firer`; an `EFFECTFUL` method compiles to an immutable implementation binding and later intent/outcome correlation that is never routed through `Firer`. A nested `Workflow` remains a separately compiled child boundary rather than another enum value. Workflow supplies reusable records and deterministic transitions; consuming hosts own persistence, dispatch, effect execution, scheduling, and authority. Existing child coordination services are bounded evidence, not prerequisites for the library contract. Actions, events, lifecycle operations, and CPN transitions are not reclassified as Tasks merely because they occur inside a Workflow.

The architecture phase selects `projectkoios-snakes` as the candidate authoritative CPN firing engine beneath Workflow's control-plane semantics. Workflow retains canonical definitions, deterministic binding selection, immutable correlation, and replay rules. Live SNAKES objects are ephemeral and never persisted. The native CPN package is limited to canonical interchange validation and conformance comparison during migration. The existing restricted-profile, exact-pin, packaging, repository-map, maintained-release, and owner-parity gates remain unchanged.

A first general cyclic use case coordinates Mothership-owned architecture, implementation, and review Tasks. The Mothership graph remains immutable, acyclic, and non-executable; Workflow creates repeated phase occurrences and routes technical review outcomes through a SNAKES net until architecture evidence, production slices, refactoring, and required human gates satisfy the terminal predicate.

## Compatibility direction

Historical `0.1.0a1` SDK records, canonical bytes, identity domains, and
`ExperimentalWorkflowPureAction*` evidence remain covered by compatibility
tests. The unreleased `0.2.0a1` candidate adds the nominal Mothership-backed
`Task` and `Workflow` authoring model without compatibility aliases for
unreleased compiler or route names.

Owner adoption still begins through explicit selections and owner adapters.
Simulations, Ingestion, References, and other owners retain their existing
lifecycle and release authority until their own acceptance gates prove
compatible semantics, dependency direction, and operational behavior. The
presence of SDK classes and passing software tests does not claim owner adoption.
