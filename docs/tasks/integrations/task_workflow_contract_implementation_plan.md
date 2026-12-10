# Task/Workflow contract implementation and compatibility plan

## Status and authorization boundary

This is a historical documentation-only implementation plan for the accepted
[Task and Workflow source-contract candidate](task_workflow_source_contract_candidate.md).
The current unreleased implementation supersedes its pre-implementation status:
the compiler consumes source `Workflow` values directly, and child-run contracts
use `TaskContentIdentity`, constructor/method boundary identities, and port names
rather than legacy definition revisions or port declarations. The remaining text
records the earlier plan and does not describe the current source layout.

The exact recommended future target is the existing distribution
`projectkoios-workflow-sdk` at version `0.2.0a1`, under the existing
`projectkoios.workflow.sdk` import root. This selects a documentation target; it
does not change the package, accept the implementation, or publish an artifact.
A distinct distribution or import root is out of scope unless owner review finds
an unreconcilable compatibility conflict.

The operator authorized this plan, not code. This document does not authorize:

- changing or republishing `projectkoios-workflow-sdk==0.1.0a1`;
- changing package metadata to `0.2.0a1`;
- implementing or exporting new SDK symbols;
- Simulations, Ingestion, or KSD dependencies or adapters;
- effectful execution, child lifecycle, terminal delivery, cancellation, or
  containment;
- migration or rewriting of retained records;
- commit, push, release, or deployment.

The plan is constrained by clean-pinned Simulations revision
`c69c3fe5a949e631c6201f2f7d92297c90a5eb11`, clean-pinned Ingestion revision
`df29924c72722fbd2eaef524ba8415cdb31c894f`, and the optional provisional KSD
boundary evidence. Owner review of this plan precedes any implementation request.

## Generic Task/Workflow contract implementation gate

**Gate state: closed.** It may open for one explicitly bounded code slice only
when all of these entry conditions are recorded:

1. Simulations and Ingestion accept the exact common contract and this exact
   implementation/compatibility plan.
2. The target is exactly the unreleased
   `projectkoios-workflow-sdk==0.2.0a1` source candidate in the existing SDK
   package and import root.
3. Every candidate dependency and identity has a closed SDK-owned definition or
   an explicit nominal conversion/unsupported decision; no service identity
   leaks into the SDK.
4. Canonical serialization and identity profiles state exact fields, bytes,
   domains, bounds, self-exclusions, and strict decode/re-encode behavior.
5. The accepted adversarial matrix covers immutability, role partition,
   mappings, cycles, cardinality, authority/provenance, and compatibility.
6. A reproducible witness proves the frozen `0.1.0a1` artifact's bytes, public
   API, and import inventory remain unchanged.
7. The operator separately authorizes exact files, tests, compatibility effect,
   and reversibility for that one slice.

Opening this gate does **not** open the distinct public-API promotion, owner
adapter/adoption, effectful integration, child runtime/lifecycle, commit/push,
or release/deployment gates. Before public-API promotion, `0.2.0a1` work is an
unreleased source candidate and is not an owner dependency.

## Connection-policy selection and deferral

The initial compiler target uses exact-only direct composition. A direct edge
must preserve semantic kind, the complete payload contract when payload-bearing,
and the exact CPN color name and definition. A mismatch is unsupported
unless an explicit adapter Task is present; the compiler does not infer
compatibility or conversion.

Three broader alternatives remain deferred:

1. **Explicit connection-adapter records** may be opened as a bounded future
   slice only after pinned owner evidence identifies a required non-equal edge,
   defines deterministic conversion semantics, and supplies owner acceptance
   tests. This is the recommended extension when exact-only composition becomes
   insufficient.
2. **Adapter-only composition for all edges** remains deferred unless a future
   audit, security, or provenance requirement demands a distinct witness for
   edges whose contracts are already exactly equal.
3. **Hierarchical execution** remains deferred behind an explicit replacement
   of the flat-executable-net architecture. It is not an implementation shortcut
   for unsupported direct connections.

These alternatives are independent decisions, not successive implementation
phases. None permits implicit schema, media, codec, size, color, or payload
conversion.

## Current baselines that remain immutable

### Standalone SDK `0.1.0a1`

The exact package-source inventory at public pin
`fe600fa1b857cd030832b226a8e21e0a30f4f1b6` is:

```text
sdk/src/python/projectkoios/workflow_sdk/__init__.py
sdk/src/python/projectkoios/workflow_sdk/_validation.py
sdk/src/python/projectkoios/workflow_sdk/firing.py
sdk/src/python/projectkoios/workflow_sdk/identities.py
sdk/src/python/projectkoios/workflow_sdk/integration.py
sdk/src/python/projectkoios/workflow_sdk/payloads.py
sdk/src/python/projectkoios/workflow_sdk/py.typed
sdk/src/python/projectkoios/workflow_sdk/serialization.py
```

This is the package-source inventory, not the complete wheel archive; Slice 0
records wheel members, distribution metadata, and archive hashes separately.

Its existing identities, inline payload contract, firing records, `Firer`,
integration manifest, codecs, canonical bytes, import inventory, validation,
and hard bounds keep their exact alpha meanings. No future class is backported
under version `0.1.0a1`, and no existing identity is repurposed because a future
name is similar. Development of the separately versioned `0.2.0a1` source
candidate is not an in-place mutation or rebuild of the `0.1.0a1` artifact.

Before a later code slice, Workflow must retain an exact alpha witness:

1. identify the authoritative frozen `0.1.0a1` wheel (or explicitly label a
   clean-revision reconstruction when no released artifact is available), its
   SHA-256, and every wheel `RECORD` member hash;
2. record hashes of `pyproject.toml` and all eight package-source entries at the
   frozen revision;
3. install that wheel in an isolated environment and record modules, root
   exports, public symbols, signatures, inheritance/abstractness, record fields,
   and validation outcomes;
4. retain all accepted alpha canonical-byte and decode/re-encode vectors; and
5. run the carried-alpha subset against the separate `0.2.0a1` candidate and
   require identical old import paths, symbols, signatures, meanings, and bytes.

The outer bytes of a newly built `0.2.0a1` wheel are not compared with the
`0.1.0a1` wheel. The proof is that the identified alpha artifact is never
rebuilt or republished under the old version and that its carried public surface
and canonical behavior do not regress in the new candidate.

### Current experimental pure route

The implemented `ExperimentalWorkflowPureAction*` compiler, execution,
persistence, replay, source-authority, reservation, and durable CPN commit path
remains compatibility evidence. Its schemas, identity domains, canonical bytes,
and read behavior are not renamed or rewritten.

The future pure Task route may wrap or translate this path only through a
separately accepted compatibility boundary. A compatibility view never changes
retained alpha request/result bytes or invokes an owner during replay.

### Current experimental child route

The current child Workflow run intent, creation, coordination, execution, and
atomic persistence modules remain experimental v1 evidence:

```text
src/python/projectkoios/workflow/runtime/_child_workflow_run_*.py
src/python/projectkoios/workflow/runtime/child_workflow_run_*.py
src/python/projectkoios/workflow/execution/child_workflow_run_coordination.py
src/python/projectkoios/workflow/persistence/_child_workflow_run_atomic.py
src/python/projectkoios/workflow/persistence/child_workflow_run_*.py
```

Their readers and codecs must continue to reconstruct retained experimental
records exactly. Missing admitted inputs, identity closure, nominal authority,
narrow DTOs, or plan/profile closure are never fabricated during load or
translation.

## Target package ownership

A separately versioned future SDK owns only standard-library contract types:

| Future module | Owned surface |
| --- | --- |
| `projectkoios.workflow.sdk.identities` | New SDK-owned nominal/content identities; frozen alpha identities preserved |
| `projectkoios.workflow.sdk.payloads` | Role-free Task payload contract and exact six-field domain-payload reference |
| `projectkoios.workflow.sdk.task` | Concrete Mothership-derived Task, boundary declarations, composition references and connections, child mapping, and Task records |
| `projectkoios.workflow.sdk.workflow` | `Workflow(Task)` execution-boundary specialization |
| `projectkoios.workflow.sdk.workflow.child` | Narrow creator/observer ABCs, commands, queries, closed results, admitted inputs, exports, relations, and conflicts |
| `projectkoios.serialization` | The only typed-value and canonical JSON implementation used by SDK records |

The SDK imports no service runtime, execution, persistence, compiler, CPN
implementation, or owner package. Workflow service code may import the SDK.
Owner packages initially adapt outward and retain their direct APIs.

Workflow service packages retain these responsibilities:

| Service area | Responsibility retained by Workflow |
| --- | --- |
| compilation | Explicit definition-closure validation, flat CPN compilation, plan/profile closure, semantic implementation/source mappings |
| execution | Invocation/occurrence/attempt policy, dispatch, result reduction, exact-target reconciliation, evidence construction |
| persistence | Per-run atomic records, schema/version readers, immutable translation relations, replay inputs |
| registry/linking | Exact plan-selected implementation/manifest and deployment binding; no runtime discovery defaults |

## Five blocker-closure workstreams

### 1. SDK identity closure and typed conversions

#### Future identity inventory

Implement only the owner-accepted identities listed by the source contract.
Each identity is classified as:

- owner/authority-issued nominal;
- Workflow content-derived under an explicit domain and canonical semantic
  state; or
- frozen `0.1.0a1` type reused without reinterpretation.

No future SDK record imports `projectkoios.workflow.core.identities`.

#### Current-to-future disposition

| Current type/family | Future disposition |
| --- | --- |
| frozen SDK `0.1.0a1` identities | Reuse only where owner-accepted semantics match exactly; otherwise preserve and convert explicitly |
| `ExperimentalWorkflowTaskDefinitionIdentity` | No string relabel; require nominal Task definition plus canonical definition content to derive revision identity |
| `ExperimentalWorkflowTaskInstanceIdentity` | No direct conversion; require containing definition identity, canonical instance ordinal, and referenced definition revision |
| experimental invocation/occurrence/attempt identities | Convert only through a versioned profile proving complete semantic inputs; otherwise retain a translation relation |
| `ExperimentalWorkflowExecutionPlanIdentity` | Never promote directly; opaque text cannot prove accepted plan/profile closure |
| `ExperimentalWorkflowChildDefinitionIdentity` | No direct revision conversion without exact immutable definition content |
| `ExperimentalWorkflowChildRunIdentity` | Retain as v1 preallocated-role evidence; map to a future child target only through an explicit reviewed derivation/translation record |
| full-runtime run/subject/state/external-reference identities | Never import or alias into SDK; use typed conversion or replace with the distinct accepted SDK domains |
| generic external reference used for creator/observer | No conversion to authority; require newly issued distinct creator/observer identities and provenance |

Every conversion function is pure, exact-type checked, versioned, and returns a
closed converted/unsupported/conflict result. Conversion never guesses missing
content or authority.

#### Required evidence

- complete AST import-closure test;
- one classification entry for every promoted identity;
- domain-separator and self-exclusion vectors;
- cross-class equal-string rejection;
- malformed/oversized/control/path rejection; and
- explicit unsupported results for incomplete v1 evidence.

### 2. Canonical records and serialization

Define a versioned canonical semantic state and codec for each promoted record.
Derived identities exclude their own identity field. A record-defined
`contract_version` appears exactly once; the six-field
`WorkflowDomainPayloadReference` adds no generic field and retains the accepted
`projectkoios.workflow.payload-reference:1` derivation.

Canonical work is ordered by dependency:

1. lexical/content identity validation;
2. role-free `WorkflowTaskPayloadContract`;
3. six-field payload reference and identity;
4. ports and pure/effectful route records;
5. atomic/Workflow definitions, instances, mappings, and definition closure;
6. admitted inputs and child export declarations;
7. create/observe DTOs and closed results; and
8. plan/profile and deployment-binding records owned by compilation/linking.

For every record retain:

- exact field set and exact built-in types;
- canonical tuple order and uniqueness;
- bounds and optionality;
- value-versus-evidence invariants;
- content-identity derivation vectors;
- strict unknown/missing/duplicate-key rejection;
- decode, typed reconstruction, canonical re-encode, and byte-equality checks;
- independent malformed and cross-identity adversarial vectors.

No codec resolves artifacts, reads owner bytes, invokes owners, performs
registry lookup, or constructs authority.

### 3. Exact child inputs and narrow adapter DTOs

#### Durable intent v2

A new child-intent schema version retains:

- parent Task invocation and occurrence;
- exact child definition revision and content-derived plan;
- child subject and preallocated target;
- canonical ordered `ChildRunAdmittedInput` records;
- exact export declarations; and
- immutable provenance/admission evidence references.

It retains no owner bytes, live codecs/stores, paths, providers, or credentials.
The existing v1 schema and reader remain intact. A v1 record missing these facts
loads only as v1 evidence and cannot be promoted to a v2 permit.

#### Narrow adapter boundary

Future creator and observer adapters receive only accepted SDK commands/queries
and return only accepted closed SDK results. They do not receive Workflow
repositories, permits, retained revisions, attempt history, services, or durable
Workflow evidence records.

Workflow execution performs this sequence:

1. load and validate exact v2 intent and permit;
2. construct and durably retain one exact creation dispatch;
3. construct the narrow `ChildRunCreateCommand`;
4. invoke one configured creator through the final validating template;
5. validate the closed result and exact correlations;
6. construct the Workflow-owned runtime relation and durable evidence;
7. persist evidence in the parent run's own atomic boundary; and
8. on ambiguity, issue a query-only observer request for the original target.

Reconciliation never creates, changes target, advances the parent, admits an
export, or claims terminality.

#### v1 compatibility

- v1 creator/observer ports remain experimental compatibility surfaces until
  all retained v1 evidence is classified.
- no automatic adapter maps a broad v1 port invocation to the future narrow
  SDK port when exact admitted inputs, authority, deployment, registry source,
  or observed snapshot is absent;
- any supported translation records exact v1 identity, v2 identity, translator
  identity/version, source revision, and a semantic witness; and
- failed or unsupported translation leaves v1 bytes unchanged and creates no
  v2 successor.

### 4. Nominal authority and provenance

Introduce distinct SDK-owned domains and Workflow-owned validation for:

- creator authority for one exact dispatch;
- semantic creator implementation and integration manifest;
- creator deployment binding content-bound to that manifest;
- query-only registry-observer authority;
- registry source;
- optional requested snapshot coordinate;
- actual observed registry revision/snapshot; and
- retained source observation reference.

Authority issuance remains external. Workflow validates supplied authority and
correlation but does not mint provider, calculator, artifact, publication,
export-admission, scientific, or owner-acceptance authority.

Remove no generic v1 field. Future v2 construction rejects a generic
`WorkflowExternalReferenceIdentity` where a distinct authority or provenance
type is required.

### 5. Plan/profile closure

The future `WorkflowExecutionPlanIdentity` is content-derived from a canonical
plan that closes:

- exact `WorkflowDefinitionClosure`;
- flat CPN bytes/digest and full CPN execution profile;
- initial-marking contract;
- Task-instance/transition mappings and route contracts;
- port/payload/color mappings;
- exact pure/effect lifecycle implementation descriptors;
- integration manifests;
- authoritative source/request mappings;
- transition-to-implementation bindings;
- child definition/plan/export/terminal requirements; and
- compiler identity/version.

Deployment bindings separately select location, worker/environment, authority,
and provider resources while content-binding the plan-selected semantic
implementation. They cannot select a new implementation or mutate plan
semantics.

Current `ExperimentalWorkflowPureActionExecutionPlanIdentity`,
`ExperimentalWorkflowPureActionCpnPlanIdentity`, and
`ExperimentalWorkflowExecutionPlanIdentity` remain bounded evidence and are not
promoted as the complete future identity.

## Generic contract implementation slices

Slices 0–4 are the bounded sequence governed by the generic contract
implementation gate. Opening the gate authorizes at most one named slice, never
the sequence as a whole.

### Slice 0 — frozen-alpha witness and bounded-scope authorization

Completed without code:

- [x] record `projectkoios-workflow-sdk==0.2.0a1` and the existing package/import
  root as the exact unreleased implementation target;
- [x] retain the exact `0.1.0a1`
  [frozen-alpha witness](task_workflow_slice_0_frozen_alpha_witness.md); and
- [x] prepare the exact owner-reviewed
  [Slice 1 bounded request](task_workflow_slice_1_bounded_request.md), naming
  files, types, profiles, tests, effects, and reversibility.

No SDK implementation occurred in Slice 0. Separate operator authorization for
Slice 1 remains required.

### Slice 1 — identities, payloads, and canonical primitives

After separate authorization:

- add only the accepted new identity classes;
- add role-free Task payload contract and six-field reference;
- add private canonical helpers/codecs and exhaustive vectors;
- keep the frozen alpha API and behavior unchanged, and add no new public-root
  exports before the distinct public-API promotion gate; and
- prove exact alpha artifact/API preservation.

**Gate:** dependency closure, canonical vectors, isolated build/install, and
alpha non-regression pass. No source Task classes or child ports yet.

### Slice 2 — closed definitions and sealed source classes

- implement definitions, routes, ports, instances, mappings, and explicit
  definition closure;
- implement concrete immutable `Task` and its `Workflow(Task)` execution-boundary specialization;
- implement local-validation versus compiler-closure separation; and
- reject mutable/live source state, route ambiguity, incomplete role coverage,
  kind mismatch, invalid ordinal/order, and definition cycles.

**Gate:** all construction/subclass/mutation/cycle vectors pass in an isolated
SDK environment. No runtime service consumes the new types.

### Slice 3 — compiler and plan/profile closure

- compile one synthetic pure atomic definition and one synthetic composite
  definition through explicit immutable closure;
- bind exact CPN profile, semantic implementation, manifest, source mappings,
  and transition bindings;
- retain deployment binding as a separate content-bound artifact; and
- add no effect or owner invocation.

**Gate:** every semantic mutation changes the expected identity; deployment-only
mutation changes only deployment identity; replay reconstruction uses retained
records and no registry default.

### Slice 4 — narrow child DTO contract

- implement admitted inputs, exports, relation/conflict records, commands,
  queries, closed result variants, and final validating creator/observer ABCs;
- keep these types unused by production execution; and
- prove exact correlations, reason/failure bounds, conflict ordering, optional
  observation invariants, and authority-domain separation.

**Gate:** SDK tests and architecture import tests pass; no repository/service/
codec type appears in adapter signatures.

## Separately gated follow-on sequence

The following slices are compatibility/adoption sequencing only. They are not
opened by the generic contract implementation gate or by acceptance of Slices
0–4.

### Slice 5 — later child orchestration and persistence gate

- add v2 intent/dispatch/evidence schemas and readers without changing v1;
- adapt Workflow coordinator construction/reduction to the narrow SDK DTOs;
- keep per-run commits atomic and parent/child commits separate;
- return unsupported for incomplete v1-to-v2 translation; and
- preserve every v1 byte and reader.

**Gate:** crash, conflict, ambiguity, idempotency, recurrence, query-only
reconciliation, legacy-read, and no-automatic-creation tests pass. This slice
still does not implement child lifecycle, terminal delivery, cancellation, or
containment, each of which remains another later gate.

### Slice 6 — later pure-action compatibility/migration gate

- describe one existing durable pure-action route as a future pure Task through
  an explicit translation/view;
- preserve all current request/result/evidence bytes and identity classes;
- compare exact field/variant behavior and retained replay; and
- perform no owner invocation during replay.

**Gate:** old and new views reconstruct the same bounded semantic witness; no
legacy history is rewritten and no SDK alpha identity is relabeled.

### Slice 7 — later owner conformance/adoption gate

Simulations and Ingestion may later test owner-controlled outward adapters
against exact pinned contracts. Ingestion still requires its own combined A-to-B
adapter and strict codecs. Simulations retains its facade/SNAKES and QE/VASP
boundaries until separately authorized migration evidence exists.

KSD may later map its six-field references through a narrow KSD-owned adapter;
it does not implement Workflow identity, authority, DTO, persistence, or plan
closure.

No owner conformance slice authorizes adoption, dependency changes, scientific
execution, publication, or production effects.

## Required adversarial matrix

Every implementation slice must preserve or add the applicable vectors:

- exact type and Boolean-as-integer rejection;
- ASCII/control/path and collection/byte bounds;
- derived-identity self-exclusion and mismatch;
- equal-string cross-domain substitution;
- repeat-access snapshot object identity;
- subclass-added `__dict__`, slots, fields, mutable state, and override attacks;
- missing/extra/orphan input/output/evidence roles;
- owner-value/evidence kind mismatch and implicit-conversion rejection;
- cardinality, ordinal, order, duplicate, and fan-in/fan-out changes;
- incomplete/duplicate/cyclic definition closure;
- implementation/manifest/source/transition-binding drift;
- parent run equals child Workflow run rejection;
- retry reusing occurrence/request/target and recurrence allocating new ones;
- create/observe conflict and indeterminate results;
- requested versus actually observed registry snapshot mismatch;
- repository/service/codec leakage into SDK DTOs;
- v1 missing-field translation refusal;
- no exactly-once external creation or cross-run atomicity claim;
- retained replay with no owner invocation or registry default; and
- exact `0.1.0a1` public API/source/wheel non-regression.

## Review and authorization gates

Before implementation planning is considered complete:

- [x] Simulations reviewed this file against clean pin
  `c69c3fe5a949e631c6201f2f7d92297c90a5eb11` and the accepted child boundary:
  `ReviewOutcome: NO_BLOCKING_FINDINGS`; `OperatorRequest: NONE`.
- [x] Ingestion reviewed this file against clean pin
  `df29924c72722fbd2eaef524ba8415cdb31c894f` and the accepted no-child,
  no-adapter boundary: `ReviewOutcome: NO_BLOCKING_FINDINGS`;
  `OperatorRequest: NONE`.
- [x] Workflow reconciled the deterministic blocker-count, one-slice sequencing,
  and exact frozen package-source inventory corrections. No review finding
  remains.

Slice 0 is complete: the frozen-alpha witness and bounded Slice 1 request are
recorded, and both owners returned `NO_BLOCKING_FINDINGS`. Workflow may now
request separate operator authorization for Slice 1 alone. The exact request
names the fixed `projectkoios-workflow-sdk==0.2.0a1` target, files, types,
profiles, compatibility effect, test scope, and reversibility. Owner review
alone authorizes no code.
