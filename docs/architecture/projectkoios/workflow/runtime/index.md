# `projectkoios.workflow.runtime` architecture

> **Status: provisional architecture iteration 2.** Pure atomic Task execution is
> implemented as a bounded experimental path. Workflow-backed execution now has
> durable child intent, preparation, and creation-coordination foundations; a
> production child-registry adapter, terminal delivery, cancellation,
> containment, and complete replay remain incomplete.

## Responsibility

Runtime owns durable Workflow runs around the restricted SNAKES CPN execution boundary: canonical marking revisions, selected bindings, reservations, Task invocations, transition occurrences, attempts, effect lifecycle correlation, child Workflow runs, terminal delivery, cancellation, reconciliation, checkpoints, and replay.

The [`runtime.development`](development/) boundary applies those generic capabilities to repeated architecture, exploratory implementation, review, production-slice, and refactoring occurrences. Mothership Tasks remain immutable non-executable definitions; runtime iteration never becomes a cyclic Task dependency graph or mutable Task status.

A parent run contains Task invocations. Atomic Tasks use pure or effectful
execution routes. A workflow-backed Task retains exact child intent before any
creation effect and later creates a separate child Workflow run with its own plan,
marking, history, and replay. Parent and child state are never merged; only an
admitted correlated child terminal delivery may supply the parent Task result.

The implemented intent record binds the parent run and state, generic Task
binding, invocation, occurrence, child definition and plan, child subject, and
opaque owner correlations. One occurrence has one stable idempotency identity;
retry attempts do not create new intent, while recurrence requires a new
occurrence. The retained-intent permit grants orchestration admission only and
is not execution, staging, publication, or scientific authority.

Creation-preparation records now relate that stable intent to distinct Task
attempts and one preallocated child Workflow run identity whose nominal domain is
separate from the parent run. The sole initial operation conflicts on drift;
later reconciliation copies the original target and cannot allocate a duplicate.

Immutable coordination records add durable-before-effect dispatch, distinct
creator and registry-observer source authority, and an explicit relation from
dedicated child-role identities to actual runtime identities. The coordinator
that invokes these ports belongs to `projectkoios.workflow.execution`, not this
effect-free contract module. A retained dispatch is never automatically
redispatched; missing or indeterminate evidence requires exact reconciliation.
Workflow currently supplies no production owner creator or authoritative
registry adapter.

Runtime does not own Mothership Task semantics, source compilation, provider discovery, domain result semantics, scientific acceptance, human acceptance, or SNAKES net rules. Actions, events, UI work items, lifecycle commands, and CPN transitions are projections or evidence, not substitutes for Task, occurrence, attempt, or run identity.
