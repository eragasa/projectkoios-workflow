# Task and Workflow composition model

## Objective

Define the common composition language needed to break owner monoliths into
cohesive durable units without moving owner semantics into Workflow. A parent
Task sees only child Tasks. Any Task may be structurally composite. `Workflow`
is the sole Task specialization and denotes a separately compiled and persisted
execution boundary, so a parent invocation creates a distinct child Workflow
run.

This task selects terminology and semantic boundaries before selecting a final
Python API. It does not add `Task` or `Workflow` to the released SDK alpha. The
current owner shapes and provisional boundary conclusions are recorded in the
[two-owner inventory](task_workflow_owner_inventory.md).

## Owner evidence

Simulations already demonstrates provider-specific implementations of one
calculator-neutral Task role:

- `PwDftScfHandlerTask` retains shared SCF task correlation;
- `QePwDftScfTask` and `VaspPwDftScfTask` retain different backend resources;
- `QePwDftScfActionHandler` and `VaspPwDftScfActionHandler` execute the common
  SCF action/event lifecycle; and
- `LocalPwDftScfWorkflow` keeps the lifecycle topology calculator-neutral.

Ingestion supplies the structurally independent owner shape at clean immutable
revision `df29924c72722fbd2eaef524ba8415cdb31c894f`. It has deterministic pure
Page Evidence A and Evidence Enrichment B stages with rich exact provenance,
but no standalone combined A-to-B action or strict public A/B transport
envelope. Existing `PageProjection*` Python symbols remain exact current code
names; they do not name the capability or a future adapter. Its durable
one-document publication is a synchronous atomic effectful lifecycle,
its current read is a query, and it has no natural child Workflow route. These
differences test that the common contract does not assume simulation resources,
force every owner into a child Workflow, or turn internal stages into Tasks.

## Required semantic model

- [x] Define `Task` as the parent-visible unit of work.
- [x] Define `Workflow` as the sole `Task` specialization and as a separately
  compiled and persisted execution boundary.
- [x] Permit ordinary Tasks to be leaf or composite mini-CPNs through their
  parent-local immutable child Task mapping.
- [x] Require Task composition to contain Task values; do not create a second
  parent-facing collection named child workflows.
- [x] When a Task is backed by a Workflow, create and retain a distinct child
  Workflow run rather than executing the child graph inside the parent run.
- [x] Distinguish reusable Task definition, definition-/plan-scoped Task
  instance, Task invocation, occurrence, attempt, and result identities.
- [x] Distinguish Tasks from owner actions, events, CPN transitions, lifecycle
  commands, providers, handlers, and evidence records.
- [x] Keep every executable net instance flat. Workflow-backed Tasks correlate a
  separately compiled child plan; they do not embed its CPN graph into the
  parent definition.
- [x] Reject direct and indirect self-nesting in the retained definition closure.

## Composition vocabulary

- **Boundary** and **port** name static declarations only.
- **Binding** is a supplied value or immutable reference for a declared input.
- **Invocation** is an authored request to a declared method.
- **Reference** is an immutable authored endpoint or terminal-result reference.
- **Connection** is a parent-local composition edge between references.

Boundary identities never include the enclosing Task identity. Task content
identity includes its boundary declarations. Bindings, invocations, references,
and connections are not fields of a boundary declaration.

## Selected connection rule and deferred alternatives

The selected initial rule is exact-only direct composition:

- control connects only to control;
- payload-bearing ports connect only when their complete payload contracts are
  equal;
- connected ports use equal CPN color names and color definitions; and
- any difference requires an explicit adapter Task rather than inferred
  conversion, subtyping, or coercion.

The following are deferred alternatives, not maturity stages that the project is
expected to traverse:

- [ ] **Explicit connection-adapter records** are deferred until pinned owner
  evidence demonstrates a required connection between non-equal contracts or
  colors and the owner supplies deterministic conversion and acceptance
  semantics. This is the preferred future extension when a real mismatch must
  be supported.
- [ ] **Adapter-only composition for every edge** is deferred indefinitely. It
  may be reconsidered only if an audit, security, or provenance policy requires
  a distinct adapter witness even for exactly equal endpoints. It is not the
  default evolution path because it adds records without changing semantics.
- [ ] **Hierarchical execution instead of flat composition** is deferred behind
  a replacement architecture decision. It may be reconsidered only if the
  accepted flat-net invariant is explicitly retired; it is not a fallback for
  a connection mismatch.

No deferred alternative authorizes compiler-inferred compatibility.

## Definition and execution separation

- [x] Represent Task definitions and instances as immutable bounded values.
- [x] Keep execution behavior in a nominal handler, firer, or child Workflow run
  service; a retained Task definition contains no callable, executable, path,
  credential, repository, worker object, or provider object.
- [x] Permit owner-controlled Task specializations such as QE and VASP without
  moving backend fields into the generic SDK.
- [x] Treat the existing SDK `Firer` as the validated owner boundary for one
  pure Task.
- [ ] Encapsulate the current durable pure-action services as the execution
  strategy for a pure Task only after the common Task contract is implemented.
- [x] Keep effectful Task execution behind the separate effectful-integration
  gate.
- [x] Retain owner payload bodies, arrays, matrices, spectra, native artifacts,
  private locators, and backend configuration outside compact Workflow state.

## Task-boundary test

Promote an owner operation to a Task only when at least one of these properties
is required:

- independent reuse or substitution;
- independent durable identity or evidence;
- isolated failure, retry, or authority scope;
- replay, cache, or restart from an admitted result;
- fan-out, fan-in, or independent scheduling; or
- a separately testable owner contract.

Private numerical helpers and implementation-only transformations remain normal
methods or owner Actions. Parameterization alone does not create a Task.

## Required owner evidence

- [x] Inventory the common Simulations SCF lifecycle and exact QE/VASP Task
  variation points without changing the owner implementation.
- [x] Establish that a generic Task model must not flatten QE and VASP resources
  into one universal provider record.
- [x] Pin and review the clean immutable Ingestion revision
  `df29924c72722fbd2eaef524ba8415cdb31c894f` without changing the owner.
- [x] Identify Ingestion A, B, future atomic A-to-B, managed-verification,
  publication, query, helper, and no-child-route classifications.
- [x] Establish that a generic Task model must preserve opaque Ingestion
  identities and must not require every owner to expose every execution route.
- [x] Obtain exact owner acceptance of the resulting Ingestion sections and
  common invariants.
- [x] Define the
  [candidate nominal Task source and `Workflow(Task)` contract](task_workflow_source_contract_candidate.md)
  without expanding SDK `0.1.0a1`.
- [x] Obtain exact Simulations and Ingestion review of that candidate.
- [x] Draft the
  [implementation and compatibility plan](task_workflow_contract_implementation_plan.md)
  covering SDK, plan, binding, runtime, persistence, compatibility, and test
  changes required by the two owner shapes.
- [x] Obtain exact Simulations and Ingestion review of that plan; both returned
  `ReviewOutcome: NO_BLOCKING_FINDINGS` and `OperatorRequest: NONE` for the
  documentation/gate freeze only.
- [x] Complete the no-code
  [frozen-alpha witness](task_workflow_slice_0_frozen_alpha_witness.md) and exact
  owner-reviewed [bounded Slice 1 request](task_workflow_slice_1_bounded_request.md).
- [ ] Obtain separate operator authorization before implementing Slice 1.

An Ingestion adapter, strict A/B codecs, byte parity, and pure implementation are
later owner-adoption gates, not missing evidence for common-contract review.
Parent/child identity and replay requirements come from the generic model and
Simulations child shape; inventing an Ingestion child Workflow is prohibited.

## Current Workflow-owned child foundation

Workflow now proceeds independently on the generic workflow-backed Task route. The bounded
[child Workflow run intent foundation](workflow_backed_task_child_workflow_run_intent_foundation.md)
distinguishes Task definition, instance, invocation, occurrence, and attempt;
binds a separately compiled child definition and plan; declares owner-value and
evidence exports; and durably retains one idempotent intent before any creation
effect. The follow-on
[creation/reconciliation foundation](workflow_backed_task_child_workflow_run_creation_reconciliation_foundation.md)
relates Task attempts to one preallocated child Workflow run target and immutable
closed observations. The bounded
[creation-coordination foundation](workflow_backed_task_child_workflow_run_creation_coordination_foundation.md)
then retains an exact dispatch before invoking a configured nominal creator and
uses a separate registry observer for exact-target reconciliation. It supplies
no production owner creator or authoritative registry adapter and does not
implement terminal delivery, cancellation, containment, or complete replay.

The current surface also does not close the owner-facing SDK identity graph,
bind exact admitted child inputs, nominally separate creator and
registry-observer authority/provenance, expose narrow owner command/query DTOs,
or prove plan/profile closure. These remain Workflow-owned promotion blockers,
not owner-adapter or KSD responsibilities.

Ingestion is the structurally independent second owner for this common-contract
gate. It supplies no child Workflow candidate; that absence constrains the
common model rather than blocking the generic Workflow-owned child route. KSD
historical campaigns may supply optional provisional adoption fixtures only.
KSD is not the second-owner gate. SDK identity closure, exact child-input
contracts, creator/observer authority and provenance separation, narrow adapter
DTOs, persistence/orchestration, and plan/profile closure are unresolved
Workflow-owned requirements and promotion blockers, not KSD responsibilities.

## API gate

The clean immutable Simulations and Ingestion inventories opened the
common-contract review/freeze, and both owners accepted the exact
[source-contract candidate](task_workflow_source_contract_candidate.md).
That candidate freezes the future concrete `Task` and `Workflow(Task)` source direction with explicit class-owned validation and standard Project Koios serialization. Implementation, public-API promotion, versioned compatibility,
and owner adoption remain separately gated; standalone SDK `0.1.0a1` remains
pure-firing only.

## Exclusions

This task does not authorize calculator or publication execution, effect
migration, removal of SNAKES, Ingestion or KSD mutation, an Ingestion adapter,
direct owner inheritance from an unreleased SDK, or conversion of every owner
stage into a durable Task.
