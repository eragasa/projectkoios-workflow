# Effectful integration gate

## Objective

Prevent calculators, schedulers, OCR processes, remote services, and other
effects from adopting an incomplete Workflow method boundary. This gate
separates reusable Workflow-library semantics from host-owned operational
adoption. Passing software verification does not designate an artifact,
authorize execution, or approve an owner migration.

## Task-model prerequisite

An effectful operation is a `TaskMethodRouteKind.EFFECTFUL` method, not a
special kind of Task, a call hidden behind the pure SDK `Firer`, or a child
Workflow. A child `Workflow` remains a separately compiled plan and run
boundary.

Task authoring declares only the method boundary. Operation names,
implementation revisions, immutable implementation manifests, runtime
occurrences, attempts, intents, and outcomes are selected or created after
authoring and do not change Task content identity.

## Workflow-library gate

The unreleased candidate now has bounded software evidence for:

- [x] a closed `TaskMethodRouteKind` with `PURE` and `EFFECTFUL`;
- [x] immutable effectful implementation descriptors and manifests containing
  no executable object;
- [x] separate pure and effectful implementation-selection inventories;
- [x] exhaustive route-aware compilation into semantic plan bindings;
- [x] exact argument, result, error, evidence, byte-bound, and manifest
  compatibility validation;
- [x] immutable occurrence- and attempt-correlated intents;
- [x] the closed outcomes `REJECTED_BEFORE_EFFECT`, `KNOWN_NOT_APPLIED`,
  `SUCCEEDED`, `FAILED_AFTER_APPLY`, and `AMBIGUOUS`;
- [x] exact plan-binding, intent, occurrence, and attempt correlation;
- [x] deterministic replay from retained outcomes without host reinvocation;
- [x] admission of only `SUCCEEDED` to the declared CPN result;
- [x] blocking automatic redispatch and success admission for `AMBIGUOUS`;
- [x] bounded execution with a non-effecting host: public `start` requires a
  direct intent-link `APPENDED`, `NEWLY_REGISTERED_PRISTINE` preparation, and
  immediate, exactly correlated `ADMITTED` authorization; and
- [x] pure validation of supplied retained outcomes and Workflow-owned complete
  event construction, compare-and-append, and exact-head readback.

These checks establish [Workflow software behavior](effectful_workflow_execution_architecture.md)
only. They do not supply a concrete adapter, grant, or owner journal. The
[References PDF-provision compiled-binding acceptance](../projectkoios/workflow/effectful/compiler/runtime/owner/acceptance.md)
adds bounded evidence that `WorkflowCompiler` can emit a binding for a canonical
Workflow source using the exact captured References descriptor and manifest
semantics, and that the existing runtime coordination consumes that binding
without invoking the owner effect. The fixture's synthetic Task and
method-boundary identities do not match canonical Workflow-derived identities,
so their unchanged selection fails closed. This is generic compiler/runtime
semantic continuity, not exact external-owner acceptance, owner migration, or
host adoption.

The dependency and lock now use exact Mothership `main` revision
`e04fd9a715f3cd8546186fec7fb07bbda41238b1` and require
`projectkoios==0.2.1`. Mothership PR #21 merged that revision. Isolated wheel
installation verifies that source integration. Its additive repository Task
transcript projection grants no effect, host, or deployment authority and does
not close any host-adoption gate.

## Superseded PDF-provision pilot

[References PR #44](https://github.com/eragasa/projectkoios-references/pull/44)
retained the predecessor as compatibility evidence. [Bootstrap PR #34](https://github.com/eragasa/projectkoios-bootstrap/pull/34)
closed the pilot, including implementation, joined conformance, authorization,
and synthetic or real execution. The checklist below cannot reopen it. A new
route requires separately accepted References and Applications contracts and
new composition review; neither compilation nor reference resolution selects a
successor.

## Host-adoption gate

For an independently accepted operation, application composition must supply
reviewed configuration, grants, current-authorization and history adapters,
wiring, lifecycle, containment, and safe status projection. An opaque
`AuthorizationReference` is not a grant. The operation owner must demonstrate
its own operational contract before effect execution:

- [ ] Persist the exact intent before external invocation.
- [ ] Define provider start-key derivation and collision behavior.
- [ ] Admit and revalidate host authority at the effect boundary.
- [ ] Demonstrate idempotent handling of duplicate starts and changed request
  digests under reused keys.
- [ ] Implement observation and query-only reconciliation without repeating the
  effect.
- [ ] Define separately authorized cancellation behavior.
- [ ] Test crash-before-entry, crash-after-possible-entry, response loss,
  restart, lease expiry, and recovery.
- [ ] Retain owner evidence sufficient to distinguish every closed outcome.
- [ ] Prove ambiguous attempts are reconciled rather than automatically
  redispatched.

Workflow does not own the host repository, queue, scheduler, lease, retry
policy, credential, authority issuer, provider client, or operational recovery
process used to satisfy these checks.

## Required owner proof

At least one isolated owner fixture must complete the host-adoption checklist.
The bounded References compiled-binding acceptance does not mark these items
complete: it consumes retained descriptor, manifest, intent, and outcome records
without executing or validating the owner host. Before a Simulations SCF
migration, equivalent behavior and backend-substitution rejection must be
demonstrated independently for each adopted backend. Existing owner lifecycle
implementations remain unchanged until their own migration and release gates are
satisfied.

## Exclusions

A pure SDK pilot does not satisfy this gate. An effectful owner operation must
not be hidden behind the pure firing path. Existing registration, submission,
cancellation, and provider lifecycle operations are not migrated to Workflow
merely because the reusable records and compiler path pass software tests.
