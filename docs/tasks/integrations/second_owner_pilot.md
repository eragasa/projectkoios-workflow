# Second owner common-contract review

## Objective

Use clean-pinned Ingestion evidence to test whether Workflow's pure execution
boundary and proposed Task/Workflow composition model are genuinely generic
rather than shaped around Simulations artifacts and lifecycle. This is a
common-contract review, not an implementation pilot or owner-adoption task.

It follows the
[Task and Workflow composition model](task_workflow_composition_model.md) and
constrains future public contracts before additional runtime infrastructure.

## Selected owner evidence

The structurally independent second owner is Ingestion at clean immutable
revision:

`df29924c72722fbd2eaef524ba8415cdb31c894f`

The owner confirmed zero tracked or untracked changes before and after its
read-only inspection. No runtime state, publication-store state, asset bytes,
private source bytes, or effect was accessed or exercised. The exact two-owner synthesis is recorded in the
[owner inventory](task_workflow_owner_inventory.md).

KSD retained-run observations remain optional provisional evidence only. KSD is
not the iteration-2 second-owner gate and must not implement Workflow's generic
identity, child-input, authority/provenance, DTO, orchestration, persistence, or
plan/profile guarantees.

## Ingestion boundary classification

The bounded owner surface establishes:

- pure Page Evidence A and pure Evidence Enrichment B as natural atomic
  candidates with distinct typed request, result, ordering, and provenance;
- one recommended future atomic A-to-B adapter shape using bounded opaque owner
  references while retaining every distinct A and B identity;
- no existing standalone combined A-to-B request/actionizer/result and no strict
  public A/B transport decoders;
- durable one-document publication as the primary effectful candidate, retaining
  owner journal replay, compare-and-swap, idempotency, receipt, and closed
  failures as one synchronous lifecycle;
- current-publication read as a query rather than a Task; and
- no natural workflow-backed Task or child Workflow route.

The absence of an Ingestion child route is positive generality evidence. The
common model must permit an owner to use only the routes it naturally supports
and must not invent orchestration inside an atomic owner lifecycle. Existing
`PageProjection*` Python symbols remain exact current code names and do not name
the capability or a future adapter.

## Common-contract gate

- [x] Confirm the standalone Workflow SDK alpha and Simulations durable pure
  slice remain accepted evidence.
- [x] Pin the clean immutable Ingestion owner revision.
- [x] Inventory exact Ingestion pure, effectful, query, helper, and no-child
  boundaries without changing the owner.
- [x] Confirm Workflow need not import Ingestion or parse, mint, substitute, or
  collapse owner identity domains.
- [x] Confirm one Task instance has exactly one execution route: pure atomic,
  effectful, or workflow-backed.
- [x] Obtain exact Ingestion acceptance of the drafted owner sections and common
  invariants.
- [x] Freeze the future nominal Task source and `Workflow(Task)` common contract
  after Simulations and Ingestion review.

Completion of this gate does not add types to SDK `0.1.0a1`.

## Later implementation and adoption gates

A future Ingestion pure pilot requires all of the following owner-owned inputs:

- a narrow standalone A-to-B adapter or another accepted exact Task boundary;
- strict bounded request, result, and evidence codecs;
- role, owner, type, schema, codec, representation, media-type, and byte-bound
  declarations;
- canonical decode/re-encode equality where byte parity is claimed;
- immutable source authority and retained-evidence replay; and
- negative malformed, stale-source, wrong-correlation, bound, duplicate, and
  owner-non-reinvocation evidence.

Exact field/variant mapping, semantic behavior, ordering, multiplicity, and
provenance parity are distinct from canonical-byte or digest parity. The latter
may be claimed only where an accepted owner codec guarantees it.

Managed verification and durable publication remain behind the separate
[effectful integration gate](effectful_integration_gate.md). The common-contract
review does not authorize either effect.

## Generality questions answered

- Owners may keep rich typed records internally while Workflow retains only
  bounded opaque identities, descriptors, references, and correlations.
- A cohesive pure route need not expose every internal deterministic stage as a
  Task.
- An atomic synchronous owner lifecycle must not be wrapped in a child Workflow
  merely to exercise generic composition.
- Simulations provider specialization and Ingestion provenance-rich projection
  can share a generic Task model without adding either owner's fields to the
  SDK.
- Direct owner APIs remain authoritative; Workflow success does not imply owner
  or scientific acceptance.

A required owner-specific field in the generic SDK triggers architecture review
rather than automatic expansion.

## Exclusions

This review authorizes no SDK `0.1.0a1` expansion, Ingestion adapter or
dependency, publication or managed-verification effect, child lifecycle,
owner-data access, migration, owner mutation, commit, push, release, deployment,
or compatibility claim beyond the clean-pinned inventory.
