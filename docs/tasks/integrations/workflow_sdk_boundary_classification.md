# Workflow SDK boundary classification

## Objective

Classify the complete experimental child Workflow run surface before adding
lifecycle behavior or expanding the standalone SDK distribution. The
classification follows the canonical
[Workflow nomenclature](../../contracts/workflow-nomenclature.md) and separates
owner-facing integration contracts from Workflow orchestration, persistence,
and private implementation.

Classification as an SDK **candidate** does not add a type to
`projectkoios-workflow-sdk==0.1.0a1`, establish compatibility, or authorize
owner migration. The owner-facing category identifies records and ports on the
current adapter boundary. It is not yet a closed, minimal, or promotable
standalone SDK surface. Simulations owner review found unresolved transitive
identity, child-input, authority/provenance, and adapter-DTO boundaries; those
are explicit promotion blockers below.

## Owner-facing SDK contract candidates — promotion blocked

These current records and nominal ports express Task composition, child
Workflow run intent, exact-target creation, registry observation, and explicit
mapping to actual runtime identities. They contain no persistence implementation
or orchestration service, but their dependency closure and DTO shape are not yet
suitable for SDK promotion.

### Task and composition identities

- `ExperimentalWorkflowTaskDefinitionIdentity`
- `ExperimentalWorkflowTaskInstanceIdentity`
- `ExperimentalWorkflowTaskInvocationIdentity`
- `ExperimentalWorkflowTaskOccurrenceIdentity`
- `ExperimentalWorkflowTaskAttemptIdentity`
- `ExperimentalWorkflowExecutionPlanIdentity`
- `ExperimentalWorkflowChildDefinitionIdentity`
- `ExperimentalWorkflowBackedTaskBinding`
- `ExperimentalWorkflowBackedTaskBindingIdentity`

### Export and intent contracts

- `ExperimentalWorkflowChildExportKind`
- `ExperimentalWorkflowChildExportDeclaration`
- `ExperimentalWorkflowChildExportDeclarationIdentity`
- `ExperimentalWorkflowChildRunIntent`
- `ExperimentalWorkflowChildRunIntentIdentity`
- `ExperimentalWorkflowChildRunIdempotencyIdentity`
- `ExperimentalWorkflowChildRunCreationPermit`
- `ExperimentalWorkflowChildRunCreationPermitIdentity`

### Exact-target creation contracts

- `ExperimentalWorkflowChildRunIdentity`
- `ExperimentalWorkflowChildRunCreationAttempt`
- `ExperimentalWorkflowChildRunCreationAttemptIdentity`
- `ExperimentalWorkflowChildRunCreationAttemptKind`
- `ExperimentalWorkflowChildRunCreationOperationIdentity`
- `ExperimentalWorkflowChildRunCreationRequestIdentity`
- `ExperimentalWorkflowChildRunCreationDispatch`
- `ExperimentalWorkflowChildRunCreationDispatchIdentity`

### Creator and registry-observer contracts

- `ExperimentalWorkflowChildRunCreator`
- `ExperimentalWorkflowChildRunRegistryObserver`
- `ExperimentalWorkflowChildRunCoordinationSourceKind`
- `ExperimentalWorkflowChildRunCoordinationEvidence`
- `ExperimentalWorkflowChildRunCoordinationEvidenceIdentity`
- `ExperimentalWorkflowChildRunCoordinationEvidenceStatus`
- `ExperimentalWorkflowChildRunRuntimeRelation`
- `ExperimentalWorkflowChildRunRuntimeRelationIdentity`

These are candidates for a future SDK alpha, not accepted additions to the
current SDK distribution. The creator and observer ports grant only exact child
Workflow run orchestration and observation authority. They grant no provider,
calculator, publication, export-admission, or scientific authority.

### Unresolved transitive identity closure

The candidate records currently depend on these full-runtime identities from
`projectkoios.workflow.core.identities`:

- `WorkflowDefinitionIdentity`
- `WorkflowExternalReferenceIdentity`
- `WorkflowRunIdentity`
- `WorkflowStateIdentity`
- `WorkflowSubjectIdentity`

This is not a closed SDK dependency graph. In particular, the current SDK
distribution already defines a distinct nominal
`projectkoios.workflow_sdk.identities.WorkflowDefinitionIdentity`; it is not
interchangeable with the full-runtime class of the same short name. No candidate
may be promoted until Workflow either establishes one canonical SDK-owned
identity set or defines explicit, tested conversions without relabeling nominal
identities. The complete dependency closure must then be classified again.

### Promotion blockers from Simulations owner review

1. **Exact child inputs are absent.** Bindings declare exports, but the intent
   does not yet declare bounded, role-named child inputs or occurrence-specific
   admitted input references. Owner correlation identities cannot be treated as
   input values. A future contract must bind owner contract and representation
   identities, value-versus-evidence kind, exact opaque retention/reference
   identity, and bounded digest/length metadata without persisting owner bytes
   or provider objects. It must be able to preserve KSD's typed six-field
   payload reference semantics: payload identity, schema identity, media type,
   digest, byte size, and artifact/retention identity.
2. **Authority roles and provenance are too weak.** Creator authority and
   registry-observer authority currently use the same generic external-reference
   identity. Future contracts need distinct nominal authority domains plus exact
   creator implementation/deployment or integration-manifest identity and
   observer source revision/snapshot or retained evidence reference. None may
   imply provider or scientific authority.
3. **Adapter DTOs are too broad.** Creator and observer ports currently receive
   Workflow persistence and retry correlations and return Workflow durable
   evidence. Before promotion, Workflow must retain invariant checking and
   evidence construction while adapters receive narrow immutable command/query
   DTOs and return minimal closed results. A promoted SDK facade must expose
   only SDK-owned identities, DTOs, ports, and closed results rather than
   transitively importing Workflow repository, service, or codec modules.
4. **Plan/profile closure is not proved.** An opaque execution-plan identity
   does not establish the exact definition closure, flat CPN representation,
   semantic implementation and manifest selection, source mappings, or
   deployment-binding separation required for deterministic reconstruction.
   That closure remains a separately verified Workflow compiler/linking
   property and must be complete before this child boundary is promotable.

Together with the unresolved transitive identity closure above, these are the
five current promotion blockers.

These blockers prevent SDK promotion and owner adoption; they do not invalidate
the retained experimental orchestration evidence. Lifecycle work must not widen
this adapter boundary before the blockers are resolved and reviewed.

## Workflow orchestration implementation

These types coordinate Workflow-owned durability, canonical persistence
records, fail-closed loading, and execution. Owners should not need them to
express domain Task definitions or scientific semantics.

### Intent persistence and service

- `ExperimentalWorkflowChildRunIntentJsonCodec`
- `ExperimentalWorkflowChildRunIntentLoadResult`
- `ExperimentalWorkflowChildRunIntentLoadStatus`
- `ExperimentalWorkflowChildRunIntentRepository`
- `ExperimentalWorkflowChildRunIntentRetentionResult`
- `ExperimentalWorkflowChildRunIntentRetentionStatus`
- `ExperimentalWorkflowChildRunIntentService`
- `ExperimentalWorkflowChildRunCreationPermitValidationResult`
- `ExperimentalWorkflowChildRunCreationPermitValidationStatus`

### Creation preparation and structural observation

- `ExperimentalWorkflowChildRunCreationAttemptJsonCodec`
- `ExperimentalWorkflowChildRunCreationAttemptLoadResult`
- `ExperimentalWorkflowChildRunCreationAttemptRetentionResult`
- `ExperimentalWorkflowChildRunCreationLoadStatus`
- `ExperimentalWorkflowChildRunCreationObservation`
- `ExperimentalWorkflowChildRunCreationObservationIdentity`
- `ExperimentalWorkflowChildRunCreationObservationJsonCodec`
- `ExperimentalWorkflowChildRunCreationObservationLoadResult`
- `ExperimentalWorkflowChildRunCreationObservationRetentionResult`
- `ExperimentalWorkflowChildRunCreationObservationStatus`
- `ExperimentalWorkflowChildRunCreationRepository`
- `ExperimentalWorkflowChildRunCreationRetentionStatus`
- `ExperimentalWorkflowChildRunCreationService`

### Dispatch and coordination

- `ExperimentalWorkflowChildRunCreationDispatchJsonCodec`
- `ExperimentalWorkflowChildRunCoordinationEvidenceJsonCodec`
- `ExperimentalWorkflowChildRunCoordinationLoadStatus`
- `ExperimentalWorkflowChildRunCoordinationRepository`
- `ExperimentalWorkflowChildRunCoordinationRetentionStatus`
- `ExperimentalWorkflowChildRunDispatchLoadResult`
- `ExperimentalWorkflowChildRunDispatchRetentionResult`
- `ExperimentalWorkflowChildRunEvidenceLoadResult`
- `ExperimentalWorkflowChildRunEvidenceRetentionResult`
- `ExperimentalWorkflowChildRunCoordinatorResult`
- `ExperimentalWorkflowChildRunCoordinatorStatus`
- `ExperimentalWorkflowChildRunCoordinator`

The coordinator belongs under `projectkoios.workflow.execution`; the runtime
contract modules do not import it. Repository ABCs and codecs are Workflow
implementation boundaries, not owner-domain storage contracts.

## Persistence adapters

These concrete classes adapt Workflow orchestration repositories to the opaque
atomic revision store:

- `ExperimentalAtomicRevisionChildRunIntentRepository`
- `ExperimentalAtomicRevisionChildRunCreationRepository`
- `ExperimentalAtomicRevisionChildRunCoordinationRepository`

They remain in `projectkoios.workflow.persistence` and are not SDK candidates.
They persist compact Workflow records only and do not own owner payloads,
artifacts, provider objects, or scientific evidence schemas.

## Private implementation details

All underscore-prefixed child Workflow run modules are private implementation:

- `_child_workflow_run_common.py`
- `_child_workflow_run_intent_records.py`
- `_child_workflow_run_intent_serialization.py`
- `_child_workflow_run_intent_service.py`
- `_child_workflow_run_creation_records.py`
- `_child_workflow_run_creation_serialization.py`
- `_child_workflow_run_creation_service.py`
- `_child_workflow_run_coordination_records.py`
- `_child_workflow_run_coordination_serialization.py`
- `_child_workflow_run_coordination_ports.py`
- `_child_workflow_run_coordination_repository.py`
- `_child_workflow_run_atomic.py`

Schema constants, identity-domain constants, canonical JSON helpers, revision
stream construction, result-invariant helpers, and status-mapping functions in
those modules are also private. Public use goes through the named experimental
facades and ports until a separately versioned SDK surface is accepted.

## Enforced dependency direction

Architecture verification now requires:

1. every exported child Workflow run type has exactly one classification;
2. the classification document names every classified export;
3. runtime contract modules import neither execution, persistence, CPN runtime,
   effect libraries, nor owner packages;
4. the execution coordinator imports neither persistence adapters nor owner
   packages;
5. persistence adapters import neither execution nor owner packages;
6. standalone SDK `0.1.0a1` contains no child Workflow run or workflow-backed
   Task surface; and
7. no legacy `child_task_*` module or `ExperimentalWorkflowChildTask*` API name
   exists.

## Owner review status

### Simulations

- **ReviewOutcome:** `CHANGES_REQUIRED`
- **OperatorRequest:** `NONE`
- **Nomenclature:** `Workflow-backed Task`, `child Workflow run`, and compact
  Python `ChildRun` are acceptable when they remain generic vocabulary rather
  than evidence of Simulations adoption.
- **Blocking findings:** the owner-facing child surface has four blockers:
  identity closure, exact child inputs, nominal authority/provenance, and narrow
  adapter DTOs. Workflow separately carries plan/profile closure as the fifth
  generic promotion blocker.
- **Boundary:** this is a generic contract review, not Simulations adoption,
  dependency-change, adapter-implementation, calculator-execution, release, or
  SDK-promotion approval.

### KSD — optional provisional evidence

- **ReviewOutcome:** `CHANGES_REQUIRED`
- **OperatorRequest:** `NONE`
- **Nomenclature:** `Workflow-backed Task`, `child Workflow run`, and compact
  Python `ChildRun` are compatible with KSD's prospective architecture. KSD is
  not required to rename historical `NestedWorkflow*` records or treat an owner
  `task_id` as a Workflow Task identity without a reviewed adapter.
- **Blocking findings:** the same four owner-facing child-surface blockers
  apply. KSD additionally confirms the separately carried fifth blocker:
  plan/profile conformance must remain distinct from an opaque plan identity.
  Admitted inputs must preserve KSD's typed six-field reference semantics.
- **Coverage:** no additional generic creator/registry blocker category was
  found. Terminal export admission, cancellation, staging, late delivery,
  containment, replay, and quiescence remain later lifecycle/adoption gates.
- **Boundary:** this is optional provisional compatibility evidence, not the
  iteration-2 second-owner gate, KSD adoption, historical record migration,
  scientific acceptance, implementation authorization, dependency-change
  approval, or SDK promotion.

### Ingestion

Ingestion is the structurally independent second owner alongside Simulations.
Its clean-pinned common-contract review found no blocking generic composition
issue, but it has no natural child Workflow route and has not accepted the
current promotion-blocked child Workflow run candidate as an SDK contract. Ingestion
must reassess the corrected owner-facing surface before promotion. Its existing
review authorizes no SDK expansion, adapter, dependency, effectful publication,
child lifecycle, migration, release, or deployment.

## Promotion gate

A future SDK alpha may promote a revised owner-facing candidate category only
after the transitive dependency closure, exact child-input binding, nominal
authority/provenance, narrow adapter DTOs, and plan/profile closure are
implemented and both Simulations and Ingestion reassess the result. KSD may
supply optional provisional compatibility evidence but is not the second-owner
gate. Promotion must not move Workflow services, codecs, repositories, SQLite
adapters, or lifecycle policy into owner
domain packages.

Lifecycle reconstruction is blocked until those corrections and the required
Simulations and Ingestion reviews complete. Terminal export admission, cancellation, containment, and
owner scientific acceptance remain separate later slices.
