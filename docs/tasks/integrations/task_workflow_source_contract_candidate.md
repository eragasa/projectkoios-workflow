# Task and Workflow source-contract candidate

## Status and scope

This document is the exact iteration-2 candidate accepted by Simulations and
Ingestion for common-contract freeze. It freezes names, type families, field
responsibilities, and dependency direction for a future nominal Task/Workflow
source boundary. It is not implemented, is not
part of `projectkoios-workflow-sdk==0.1.0a1`, selects no future package version,
and authorizes no owner dependency, adapter, migration, effect, child lifecycle,
release, or deployment.

The candidate is constrained by:

- Simulations revision `c69c3fe5a949e631c6201f2f7d92297c90a5eb11`;
- Ingestion revision `df29924c72722fbd2eaef524ba8415cdb31c894f`;
- the canonical [Workflow nomenclature](../../contracts/workflow-nomenclature.md);
- the accepted [two-owner inventory](task_workflow_owner_inventory.md); and
- the current five child-surface promotion blockers: SDK identity closure,
  exact admitted child inputs, nominal authority/provenance separation, narrow
  adapter DTOs, and plan/profile closure.

KSD retained-run evidence is optional and provisional. KSD may later own a
narrow adapter to an accepted pinned contract; it does not own or implement the
generic guarantees defined here.

### Owner review status

- **Simulations ReviewOutcome:** `NO_BLOCKING_FINDINGS`
- **Ingestion ReviewOutcome:** `NO_BLOCKING_FINDINGS`
- **OperatorRequest:** `NONE`

Both clean-pinned owners accept this documentation candidate for common-contract
freeze only. Acceptance is not implementation authorization, SDK/API expansion,
owner adoption, byte-parity certification, effectful execution, child lifecycle,
migration, commit, push, release, or deployment approval.

## Proposed module and exact public symbols

A future, separately versioned SDK may expose these source symbols from
`projectkoios.workflow_sdk.source`:

- `Task` — nominal ABC and root of every parent-visible source Task;
- `AtomicTask(Task)` — nominal source for exactly one pure or effectful route;
  and
- `Workflow(Task)` — nominal source for immutable Task composition.

The simple public names are deliberate. `AbstractTask` and `AbstractWorkflow`
remain architecture-document migration names and are not proposed public
aliases. `Workflow` is substitutable in a parent Task position; `AtomicTask`
is not a Workflow.

`projectkoios.workflow_sdk.identities` owns only nominal identity classes. The
new definition/composition identities are:

```text
WorkflowTaskDefinitionIdentity
WorkflowTaskDefinitionRevisionIdentity
WorkflowTaskInstanceIdentity
WorkflowTaskConnectionIdentity
WorkflowInputMappingIdentity
WorkflowExportMappingIdentity
WorkflowTaskPortDeclarationIdentity
WorkflowTaskPayloadContractIdentity
WorkflowTaskActionContractIdentity
WorkflowEffectLifecycleContractIdentity
WorkflowEffectLifecycleImplementationIdentity
WorkflowAuthoritativeSourceMappingIdentity
WorkflowTransitionImplementationBindingIdentity
WorkflowTaskRouteIdentity
WorkflowDefinitionClosureIdentity
WorkflowDomainPayloadReferenceIdentity
WorkflowChildInputAdmissionIdentity
WorkflowAdmissionProvenanceIdentity
WorkflowAdmissionEvidenceIdentity
```

`projectkoios.workflow_sdk.definitions` owns only closed frozen records and
enums:

```text
WorkflowTaskRouteKind
WorkflowTaskPortKind
WorkflowTaskPortDeclaration
WorkflowPureTaskRoute
WorkflowEffectfulTaskRoute
WorkflowAtomicTaskDefinition
WorkflowTaskInstanceDeclaration
WorkflowTaskConnection
WorkflowInputMapping
WorkflowExportMapping
WorkflowDefinition
WorkflowDefinitionClosure
WorkflowTaskDefinition  # closed nominal root
```

`projectkoios.workflow_sdk.payloads` retains the frozen `0.1.0a1`
`WorkflowPayloadContract` and `WorkflowInlinePayload` unchanged and may add:

```text
WorkflowTaskPayloadContract
WorkflowDomainPayloadReference
```

The future Task payload contract is role-free and transport-neutral; it is not
an alias or mutation of the alpha inline contract. Child adapter types are
proposed below only in `projectkoios.workflow_sdk.child_run`. Exact
serialization module names, canonical byte profiles, and the future SDK version
remain separate compatibility decisions. No symbol above is added to `0.1.0a1`
by this document.

## Nominal source ABC contract

### `Task`

`Task` is an `abc.ABC`; its base `__new__` rejects direct `Task`
instantiation and admits only the two SDK specialization families. It exposes
one concrete, non-overridable property:

```python
@property
def definition(self) -> WorkflowTaskDefinition: ...
```

The SDK base stores one exact validated definition snapshot during the final
constructor of an admitted specialization. Every `definition` access returns
that same frozen object, not a reconstruction. Definition revision identity is
therefore determined once from captured canonical semantic state.

Owners do not subclass `Task` directly. They instantiate or statelessly
subclass exactly one SDK-defined specialization, `AtomicTask` or `Workflow`.
`Task` has fixed slots for the frozen definition snapshot and sealed-state flag;
`AtomicTask` and `Workflow` add no instance slots. An admitted public subclass
must declare `__slots__ = ()` and may add only class-level convenience behavior.

`__init_subclass__()` rejects a dataclass/attrs instance-field declaration, an
instance `__dict__`, nonempty added slots, and replacement of `__new__`,
`__init__`, `__setattr__`, `__delattr__`, `definition`, snapshot storage, or
definition construction. After base construction, instance assignment and
deletion are rejected. There is no owner-overridable property or hook from
which identity-bearing state is re-read, and the frozen definition snapshot is
the sole instance state.

Construction performs no discovery, I/O, persistence, compilation, registry
lookup, CPN operation, scheduling, execution, authority check, or child
creation. It rejects ambiguous multiple inheritance, route/composition
mixtures, mutable collections, arbitrary definition variants, and live
implementation objects.

### `AtomicTask(Task)`

`AtomicTask` has one concrete non-overridable constructor:

```text
AtomicTask(
    *,
    definition_identity: WorkflowTaskDefinitionIdentity,
    input_ports: tuple[WorkflowTaskPortDeclaration, ...],
    output_ports: tuple[WorkflowTaskPortDeclaration, ...],
    route: WorkflowPureTaskRoute | WorkflowEffectfulTaskRoute,
    contract_version: str,
)
```

The constructor validates and tuple-copies the supplied declarative records,
constructs exactly one `WorkflowAtomicTaskDefinition`, and stores it once. A
pure route and an effectful route are mutually exclusive. Every route-role
tuple is unique and canonically ordered by ASCII role bytes; within the output
direction, owner-value and evidence role sets are disjoint. Pure `input_roles`
and effectful `request_roles` cover the exact declared input roles. Pure
`output_roles` and effectful `result_roles`
resolve only to `OWNER_VALUE` output ports; `evidence_roles` resolve only to
`EVIDENCE` output ports. For a pure route, `output_roles` and `evidence_roles`
together exactly partition every declared output-port role by kind. For an
effectful route, `result_roles` and `evidence_roles` do the same. Optional
production is expressed only by port `minimum_count == 0`, never by omitting a
role from the route. The source contains logical route contracts only;
exact action/lifecycle implementation descriptors, integration manifest, and
authoritative source mappings are closed by the execution plan. Provider location, resources, environment, and worker hosting
are closed separately by deployment bindings.

### `Workflow(Task)`

`Workflow` has one concrete non-overridable constructor:

```text
Workflow(
    *,
    definition_identity: WorkflowTaskDefinitionIdentity,
    input_ports: tuple[WorkflowTaskPortDeclaration, ...],
    output_ports: tuple[WorkflowTaskPortDeclaration, ...],
    task_instances: tuple[WorkflowTaskInstanceDeclaration, ...],
    connections: tuple[WorkflowTaskConnection, ...],
    input_mappings: tuple[WorkflowInputMapping, ...],
    export_mappings: tuple[WorkflowExportMapping, ...],
    contract_version: str,
)
```

The constructor validates and tuple-copies local declarative records, constructs
one `WorkflowDefinition`, and stores it once. `Workflow` declares no atomic
route. It contains no live Task instance, owner callable, firer, handler,
provider, repository, path, credential, marking, run, or payload body.

A parent references the immutable child `WorkflowDefinition` through one
`WorkflowTaskInstanceDeclaration`. Runtime nesting is selected only after the
compiler validates an explicit immutable definition closure and produces a
separately compiled, identity-closed child execution plan. The child graph is
never copied into the parent definition.

## Definition and composition records

### Identity closure

`WorkflowTaskDefinitionIdentity` is a bounded nominal role identity.
`WorkflowTaskDefinitionRevisionIdentity` is a domain-separated SHA-256 over the
exact canonical definition semantic state excluding `revision_identity`, with
the contract version included exactly once. A Task instance binds the revision
identity, not a mutable name or registry default.

The future types are SDK-owned. They import no
`projectkoios.workflow.core.identities` class. Existing full-runtime identities
and the frozen `0.1.0a1` identity set are not silently interchangeable. Any
compatibility migration must provide explicit typed, tested conversions and
must never relabel one nominal class as another because string values match.

### Identity derivation rules

Every proposed identity belongs to exactly one of these classes:

1. **Owner- or authority-issued nominal identities:**
   `WorkflowTaskDefinitionIdentity`, `WorkflowTaskActionContractIdentity`,
   `WorkflowEffectLifecycleContractIdentity`,
   `WorkflowEffectLifecycleImplementationIdentity`, `WorkflowSubjectIdentity`,
   `WorkflowRunIdentity`, creator/observer authority and provenance identities,
   registry source/snapshot identities, retained observation references, and
   admission provenance/evidence identities. Their issuing boundary validates
   bounded lexical form and provenance; generic constructors never derive one
   by copying another identity's string.
2. **Workflow content-derived identities:** definition revision, Task instance,
   connection, input/export mapping, Task payload contract, port declaration,
   route, definition closure, authoritative source mapping, transition-
   implementation binding, payload reference, input admission, Task
   invocation/occurrence/attempt, execution plan, preallocated child target,
   creator deployment binding, child export declaration, runtime relation,
   conflict observation, creation request/dispatch, create command/result,
   observe query/result, and terminal delivery.
3. **Frozen alpha types reused without reinterpretation:**
   `WorkflowFirerIdentity`, `WorkflowFirerImplementationIdentity`,
   `WorkflowTransitionBindingIdentity`, `WorkflowDefinitionIdentity`,
   `WorkflowNetInstanceIdentity`, `WorkflowTransitionIdentity`,
   `WorkflowMarkingIdentity`, `WorkflowOccurrenceIdentity`,
   `WorkflowAttemptIdentity`, `WorkflowFiringRequestIdentity`,
   `WorkflowFiringResultIdentity`, `WorkflowIntegrationIdentity`,
   `WorkflowIntegrationManifestIdentity`, `WorkflowPayloadOwnerIdentity`,
   `WorkflowPayloadTypeIdentity`, `WorkflowPayloadSchemaIdentity`,
   `WorkflowPayloadCodecIdentity`, and
   `WorkflowPayloadRepresentationIdentity`; plus the transitively embedded
   `WorkflowPayloadContract`, `WorkflowFiringBounds`,
   `WorkflowFirerDescriptor`, `WorkflowTransitionFirerBinding`, and
   `WorkflowIntegrationManifest` records. Their
   exact `0.1.0a1` semantics, validation, bounds, and derivation profiles remain
   unchanged. They are not members of class 2 merely because a future concept
   has a similar name.

Every class-2 identity uses an explicitly versioned domain separator and the
SHA-256 of canonical semantic-state bytes that exclude the derived identity
field. When a record defines `contract_version`, that field appears in semantic
state exactly once; no generic version field is added to a record that does not
define one. Constructors and decoders recompute and reject mismatch. Definition
revision excludes `revision_identity`; every other record identity similarly
excludes only its own derived field. Caller-supplied identity values are
admitted only for class 1 or an explicitly preserved class-3 field. A future replacement for any class-3 type has a distinct nominal
class and explicit typed conversion; it is never introduced by relabeling.

Task-instance identity derives from the containing nominal Workflow definition,
canonical instance ordinal, and referenced definition revision, avoiding a
cycle through the containing definition revision. Connection and mapping
identities derive from that same nominal definition plus their exact endpoints
and ordinals. The complete records still contribute to the containing
Workflow-definition revision.

### Task payload and port declarations

`WorkflowTaskPayloadContract` is role-free and transport-neutral. It contains
exactly:

```text
identity: WorkflowTaskPayloadContractIdentity
owner_identity: WorkflowPayloadOwnerIdentity
payload_type_identity: WorkflowPayloadTypeIdentity
schema_identity: WorkflowPayloadSchemaIdentity
codec_identity: WorkflowPayloadCodecIdentity
representation_identity: WorkflowPayloadRepresentationIdentity
media_type: str
maximum_owner_byte_length: int
contract_version: str
```

Its maximum is an owner payload bound, not the `0.1.0a1` inline-transport bound.
A later pure-firing adapter separately proves that an inline payload fits the
unchanged alpha limits. Artifact-reference transport validates the owner bound
without importing the artifact bytes into compact Workflow state.

`WorkflowTaskPortDeclaration` contains exactly:

```text
identity: WorkflowTaskPortDeclarationIdentity
role: str
kind: WorkflowTaskPortKind  # OWNER_VALUE or EVIDENCE
payload_contract: WorkflowTaskPayloadContract
minimum_count: int
maximum_count: int
allow_repeated_payload_reference: bool
contract_version: str
```

The port declaration identity is content-derived from role, kind, the exact
payload-contract identity, count bounds, and repeat policy. Role exists only on
the port and cannot disagree with an embedded payload contract. A declaration
contains no payload, retention locator, provider object, codec object, or
decoded owner value. Roles are unique within one direction. Counts and owner
byte bounds must fit the applicable future SDK contract limits.

### Atomic routes

`WorkflowTaskRouteKind` has exactly:

```text
PURE_ATOMIC
EFFECTFUL_ATOMIC
WORKFLOW_BACKED
```

`WorkflowPureTaskRoute` contains exactly:

```text
identity: WorkflowTaskRouteIdentity
action_contract_identity: WorkflowTaskActionContractIdentity
input_roles: tuple[str, ...]
output_roles: tuple[str, ...]
evidence_roles: tuple[str, ...]
contract_version: str
```

It does not contain a live `Firer`, firer identity, or firer implementation
identity.

`WorkflowEffectfulTaskRoute` contains exactly:

```text
identity: WorkflowTaskRouteIdentity
lifecycle_contract_identity: WorkflowEffectLifecycleContractIdentity
request_roles: tuple[str, ...]
result_roles: tuple[str, ...]
evidence_roles: tuple[str, ...]
contract_version: str
```

It does not contain a provider, executable, grant, lease, retry policy, or
lifecycle implementation.

`WORKFLOW_BACKED` is not admitted in `WorkflowAtomicTaskDefinition`; it is the
compiled parent route for a `WorkflowDefinition` referenced as a Task. This
prevents a complete Workflow from being disguised as an atomic provider call.

### Closed definition variants

`WorkflowAtomicTaskDefinition` contains exactly:

```text
definition_identity: WorkflowTaskDefinitionIdentity
revision_identity: WorkflowTaskDefinitionRevisionIdentity
input_ports: tuple[WorkflowTaskPortDeclaration, ...]
output_ports: tuple[WorkflowTaskPortDeclaration, ...]
route_kind: WorkflowTaskRouteKind  # PURE_ATOMIC or EFFECTFUL_ATOMIC
route: WorkflowPureTaskRoute | WorkflowEffectfulTaskRoute
contract_version: str
```

`WorkflowDefinition` contains exactly:

```text
definition_identity: WorkflowTaskDefinitionIdentity
revision_identity: WorkflowTaskDefinitionRevisionIdentity
input_ports: tuple[WorkflowTaskPortDeclaration, ...]
output_ports: tuple[WorkflowTaskPortDeclaration, ...]
task_instances: tuple[WorkflowTaskInstanceDeclaration, ...]
connections: tuple[WorkflowTaskConnection, ...]
input_mappings: tuple[WorkflowInputMapping, ...]
export_mappings: tuple[WorkflowExportMapping, ...]
contract_version: str
```

`WorkflowTaskDefinition` is the nominal closed base admitted only through those
two exact variants. Construction recomputes `revision_identity` and rejects a
caller-supplied mismatch. An atomic definition cannot contain composition and a
Workflow definition cannot contain an atomic route.

### `WorkflowTaskInstanceDeclaration`

A Task instance is definition-/plan-scoped and frozen. It contains exactly:

```text
identity: WorkflowTaskInstanceIdentity
task_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
contract_version: str
```

The containing `WorkflowDefinition` owns the ordered instance tuple and all
connections/mappings. The instance contains no route discriminant: its exact
route follows from the closed referenced definition variant and the compiler
rejects any ambiguity or attempted override. The instance contains no run,
invocation, occurrence, attempt, result, owner payload, or implementation
state.

### Composition mappings

`WorkflowTaskConnection` contains exactly:

```text
identity: WorkflowTaskConnectionIdentity
producer_task_instance_identity: WorkflowTaskInstanceIdentity
producer_output_role: str
producer_output_ordinal: int
consumer_task_instance_identity: WorkflowTaskInstanceIdentity
consumer_input_role: str
consumer_input_ordinal: int
contract_version: str
```

`WorkflowInputMapping` contains exactly:

```text
identity: WorkflowInputMappingIdentity
workflow_input_role: str
workflow_input_ordinal: int
consumer_task_instance_identity: WorkflowTaskInstanceIdentity
consumer_input_role: str
consumer_input_ordinal: int
contract_version: str
```

`WorkflowExportMapping` contains exactly:

```text
identity: WorkflowExportMappingIdentity
producer_task_instance_identity: WorkflowTaskInstanceIdentity
producer_output_role: str
producer_output_ordinal: int
workflow_output_role: str
workflow_output_ordinal: int
contract_version: str
```

Each record uses nominal instance identities, bounded roles, and exact
nonnegative ordinals. Local construction validates exact types, bounds, unique
record identities, unique endpoint/ordinal pairs, and canonical tuple order. It
does not claim referenced-port compatibility or transitive cycle closure.

The compiler receives an explicit immutable `WorkflowDefinitionClosure` keyed
by revision identity. It contains exactly:

```text
identity: WorkflowDefinitionClosureIdentity
root_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
definitions: tuple[WorkflowTaskDefinition, ...]
contract_version: str
```

The tuple contains each reachable definition revision exactly once in canonical
revision-identity order. The compiler validates referenced roles,
cardinalities, equal port kind, payload-contract equality, complete mapping
coverage, multi-source ordering,
repeat policy, and direct/transitive cycles without registry defaults. Every
connection, Workflow-input mapping, and export mapping preserves both
`WorkflowTaskPortKind` and the exact payload-contract identity. An
`OWNER_VALUE`↔`EVIDENCE` conversion requires a separate explicitly declared
Task; no mapping performs an implicit conversion. Mapping and closure changes
change the execution-plan identity.

## Runtime identity model

The future SDK identity closure must keep these nominal domains separate:

- Task definition and definition revision;
- definition-/plan-scoped Task instance;
- parent Task invocation;
- logical Task occurrence under that invocation;
- selected CPN transition occurrence;
- operational attempt under a stable Task occurrence;
- execution-plan identity;
- preallocated child Workflow run role/target;
- actual child Workflow run;
- child net instance; and
- child terminal delivery.

A retry creates a new attempt while reusing the Task occurrence, creation
request, and preallocated child target. Recurrence creates a new Task occurrence,
creation request, and target. Reconciliation observes only the original target.
No exactly-once external creation or cross-run atomic commit is inferred.

The exact candidate SDK-owned identity symbols are:

```text
WorkflowTaskInvocationIdentity
WorkflowTaskOccurrenceIdentity
WorkflowTaskAttemptIdentity
WorkflowExecutionPlanIdentity
WorkflowChildRunTargetIdentity
WorkflowRunIdentity
WorkflowChildTerminalDeliveryIdentity
WorkflowChildRunCreationRequestIdentity
WorkflowChildRunCreationDispatchIdentity
WorkflowChildRunExportDeclarationIdentity
WorkflowChildRunRuntimeRelationIdentity
WorkflowChildRunConflictObservationIdentity
WorkflowChildRunCreateCommandIdentity
WorkflowChildRunCreateResultIdentity
WorkflowChildRunObserveQueryIdentity
WorkflowChildRunObserveResultIdentity
WorkflowSubjectIdentity
WorkflowChildCreatorAuthorityIdentity
WorkflowChildCreatorDeploymentBindingIdentity
WorkflowChildRegistryObserverAuthorityIdentity
WorkflowChildRegistrySourceIdentity
WorkflowChildRegistrySnapshotIdentity
WorkflowRetainedObservationReferenceIdentity
```

The existing SDK `WorkflowOccurrenceIdentity` remains the identity of its
`0.1.0a1` firing/transition occurrence and is not relabeled as
`WorkflowTaskOccurrenceIdentity`. Existing SDK `WorkflowAttemptIdentity` also
retains its frozen alpha meaning. The exact child success relation reuses the
existing SDK `WorkflowNetInstanceIdentity` because it already denotes the exact
net instance and is not a run or child-target identity. A future compatibility
profile may define other explicit typed conversions only where semantics and
complete inputs match. Promotion requires a complete dependency-closure test;
none of the future identities may be imported from the full runtime
implementation.

## Exact admitted child inputs

A workflow-backed route may be dispatched only from an immutable retained
intent containing role-named admitted inputs. Each admitted input binds:

```text
identity: WorkflowChildInputAdmissionIdentity
port_declaration_identity: WorkflowTaskPortDeclarationIdentity
role: str
ordinal: int
kind: WorkflowTaskPortKind  # OWNER_VALUE or EVIDENCE
payload_reference_identity: WorkflowDomainPayloadReferenceIdentity
payload_reference: WorkflowDomainPayloadReference
provenance_identity: WorkflowAdmissionProvenanceIdentity
admission_evidence_identity: WorkflowAdmissionEvidenceIdentity
contract_version: str
```

`WorkflowDomainPayloadReference` retains exactly the six fields defined by the
CPN bindings contract: `payload_identity`, `schema_identity`, `media_type`,
`sha256`, `byte_size`, and `artifact_identity`. Its
`WorkflowDomainPayloadReferenceIdentity` is exactly
`projectkoios.workflow.payload-reference:1:<sha256(canonical-six-field-bytes)>`.
No generic version, identity, or envelope field is added to those six canonical
bytes. Owner, codec, representation, and contract identities remain in the
exact compiled payload-color/port binding.
Owner bytes, live values, providers, paths, credentials, and artifact-store
objects are excluded. The exact six-field record is proposed for promotion as
`projectkoios.workflow_sdk.payloads.WorkflowDomainPayloadReference`; its current
private candidate status must be resolved before the child boundary can be
promoted.

Admissions use canonical order `(role ASCII bytes, ordinal, admission identity)`.
For each role, ordinals are unique and contiguous from zero, count satisfies the
port bounds, and every admission identity is unique. Repeating the same payload-
reference identity is valid only when the exact port declaration sets
`allow_repeated_payload_reference`; fan-out to distinct ports remains explicit
in the compiled mappings. Reordering, dropping, or deduplicating admissions
changes semantic state and identity.

A Workflow implementation validates role coverage, value-versus-evidence kind,
schema/codec/representation closure, reference identity, bounds, digest/length
metadata, ordering, duplicate policy, and provenance correlation before
retaining intent. Owner correlation IDs are never substituted for admitted
input values.

## Nominal authority and provenance

The future SDK must define distinct nominal domains for:

- child creator authority;
- exact creator implementation and `WorkflowIntegrationManifestIdentity`;
- creator deployment binding;
- registry-observer authority;
- registry source identity;
- registry revision/snapshot or retained observation reference; and
- Workflow durable evidence identity.

Creator authority is valid only for one exact durable creation dispatch. The
manifest selects the semantic creator code; the deployment binding selects and
content-binds location/resources for that exact manifest and cannot substitute
another implementation. Registry-observer authority is query-only and cannot
create. Neither implies
provider, calculator, artifact, publication, export-admission, owner-acceptance,
or scientific authority. Generic external-reference identities are not accepted
substitutes for these domains.

## Narrow creator and registry DTOs

A future `projectkoios.workflow_sdk.child_run` module may expose nominal ABC
ports and closed DTOs with compact Python `ChildRun` names. Its exact candidate
symbol inventory is:

```text
ChildRunCreator
ChildRunRegistryObserver
ChildRunAdmittedInput
ChildRunExportDeclaration
ChildRunRuntimeRelation
ChildRunConflictObservation
ChildRunCreateCommand
ChildRunCreateResult
ChildRunCreated
ChildRunCreateExactExisting
ChildRunCreateConflict
ChildRunCreateRejected
ChildRunCreateIndeterminate
ChildRunCreateError
ChildRunObserveQuery
ChildRunObserveResult
ChildRunObservedExactExisting
ChildRunObservedAbsent
ChildRunObservedConflict
ChildRunObserveIndeterminate
ChildRunObserveError
```

The port methods are:

```text
ChildRunCreator.create(command: ChildRunCreateCommand)
    -> ChildRunCreateResult

ChildRunRegistryObserver.observe(query: ChildRunObserveQuery)
    -> ChildRunObserveResult
```

Both ports are nominal ABCs with concrete non-overridable validation templates
and protected implementation hooks, following the current SDK `Firer` pattern.

`ChildRunAdmittedInput` has the exact fields and ordering rules defined in
[Exact admitted child inputs](#exact-admitted-child-inputs).

`ChildRunExportDeclaration` contains exactly:

```text
identity: WorkflowChildRunExportDeclarationIdentity
port_declaration_identity: WorkflowTaskPortDeclarationIdentity
role: str
kind: WorkflowTaskPortKind
payload_contract_identity: WorkflowTaskPayloadContractIdentity
minimum_count: int
maximum_count: int
contract_version: str
```

Export declarations use canonical order `(role ASCII bytes, declaration
identity)` and unique roles. Their identity is content-derived under the common
self-exclusion rule.

`ChildRunRuntimeRelation` contains exactly:

```text
identity: WorkflowChildRunRuntimeRelationIdentity
creation_request_identity: WorkflowChildRunCreationRequestIdentity
parent_workflow_run_identity: WorkflowRunIdentity
parent_task_invocation_identity: WorkflowTaskInvocationIdentity
parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
preallocated_child_target_identity: WorkflowChildRunTargetIdentity
actual_child_run_identity: WorkflowRunIdentity
actual_child_net_instance_identity: WorkflowNetInstanceIdentity
child_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
child_execution_plan_identity: WorkflowExecutionPlanIdentity
child_subject_identity: WorkflowSubjectIdentity
contract_version: str
```

The parent and actual child Workflow run identities must differ. The relation is a
minimal adapter result fact, not Workflow durable evidence.

`ChildRunConflictObservation` contains exactly:

```text
identity: WorkflowChildRunConflictObservationIdentity
observed_child_run_identity: WorkflowRunIdentity | None
observed_child_net_instance_identity: WorkflowNetInstanceIdentity | None
observed_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity | None
observed_execution_plan_identity: WorkflowExecutionPlanIdentity | None
contract_version: str
```

At least one observed field is present and at least one present field conflicts
with the expected target. Conflict tuples are nonempty, bounded by the future
SDK conflict-count limit, unique by identity, and canonically ordered by
identity ASCII bytes. None of these DTOs contains owner bytes or live
codec/store objects.

### `ChildRunCreateCommand`

The immutable command contains only:

```text
identity: WorkflowChildRunCreateCommandIdentity
creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
creation_request_identity: WorkflowChildRunCreationRequestIdentity
parent_workflow_run_identity: WorkflowRunIdentity
parent_task_invocation_identity: WorkflowTaskInvocationIdentity
parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
preallocated_child_target_identity: WorkflowChildRunTargetIdentity
child_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
child_execution_plan_identity: WorkflowExecutionPlanIdentity
child_subject_identity: WorkflowSubjectIdentity
admitted_inputs: tuple[ChildRunAdmittedInput, ...]
export_declarations: tuple[ChildRunExportDeclaration, ...]
creator_authority_identity: WorkflowChildCreatorAuthorityIdentity
creator_manifest_identity: WorkflowIntegrationManifestIdentity
creator_deployment_binding_identity: WorkflowChildCreatorDeploymentBindingIdentity
contract_version: str
```

The deployment-binding identity content-binds the exact creator manifest and
cannot select another implementation. The command contains no repository
revision, retention receipt, creation permit record, Task-attempt record, retry
history, Workflow service, repository, codec, or durable evidence object.

### `ChildRunCreateResult`

Every exact create-result variant contains these common fields:

```text
identity: WorkflowChildRunCreateResultIdentity
command_identity: WorkflowChildRunCreateCommandIdentity
creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
creation_request_identity: WorkflowChildRunCreationRequestIdentity
parent_workflow_run_identity: WorkflowRunIdentity
parent_task_invocation_identity: WorkflowTaskInvocationIdentity
parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
preallocated_child_target_identity: WorkflowChildRunTargetIdentity
contract_version: str
```

Variant fields are exactly:

```text
ChildRunCreated:
    relation: ChildRunRuntimeRelation
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunCreateExactExisting:
    relation: ChildRunRuntimeRelation
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunCreateConflict:
    conflicts: tuple[ChildRunConflictObservation, ...]
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunCreateRejected:
    reason_codes: tuple[str, ...]
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunCreateIndeterminate:
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunCreateError:
    failure_codes: tuple[str, ...]
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity | None
```

Reason and failure codes are unique bounded nonempty ASCII strings in canonical
ASCII order with at most the future SDK reason-count limit. Conflict tuples obey
the exact rules above. A create error has an observation reference only if an
external observation occurred.

Every result identity is content-derived from the common and exact variant
fields. Only `ChildRunCreated` and `ChildRunCreateExactExisting` carry an
accepted runtime relation. An adapter does not construct Workflow durable
evidence identities or records. Workflow verifies exact command/result
correlation and persists the durable relation/evidence.

### `ChildRunObserveQuery`

The immutable query contains only:

```text
identity: WorkflowChildRunObserveQueryIdentity
creation_request_identity: WorkflowChildRunCreationRequestIdentity
preallocated_child_target_identity: WorkflowChildRunTargetIdentity
expected_child_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
expected_child_execution_plan_identity: WorkflowExecutionPlanIdentity
registry_observer_authority_identity: WorkflowChildRegistryObserverAuthorityIdentity
registry_source_identity: WorkflowChildRegistrySourceIdentity
requested_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity | None
contract_version: str
```

The optional requested snapshot is a read coordinate, not a caller claim about
what was observed. The query grants no creation authority and contains no
creator implementation, parent persistence revision, permit, attempt, retry
history, repository, or service.

### `ChildRunObserveResult`

Every exact observe-result variant contains these common fields:

```text
identity: WorkflowChildRunObserveResultIdentity
query_identity: WorkflowChildRunObserveQueryIdentity
creation_request_identity: WorkflowChildRunCreationRequestIdentity
preallocated_child_target_identity: WorkflowChildRunTargetIdentity
contract_version: str
```

Variant fields are exactly:

```text
ChildRunObservedExactExisting:
    relation: ChildRunRuntimeRelation
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunObservedAbsent:
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunObservedConflict:
    conflicts: tuple[ChildRunConflictObservation, ...]
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunObserveIndeterminate:
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

ChildRunObserveError:
    failure_codes: tuple[str, ...]
    registry_source_identity: WorkflowChildRegistrySourceIdentity | None
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity | None
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity | None
```

The three optional observation fields on `ChildRunObserveError` are either all
present or all absent. Failure codes and conflict tuples obey the exact bounds
and canonical ordering above. Every result identity is content-derived from the
common and exact variant fields.

Every authoritative observation carries the actual registry source, observed
revision/snapshot, and retained reference rather than copying the requested
coordinate. Only `ChildRunObservedExactExisting` carries an accepted runtime
relation. Observation never creates, retries, changes target, advances a parent,
admits an export, or claims terminality. Workflow owns invariant checking,
reduction, evidence construction, persistence, and replay.

## Plan/profile closure

`WorkflowExecutionPlanIdentity` is SDK-owned and content-derived from one closed
canonical plan representation. That representation binds:

- the exact `WorkflowDefinitionClosure` and every Task/Workflow definition
  revision;
- canonical flat CPN representation and digest, complete CPN execution profile,
  and initial-marking contract;
- Task-instance mappings, route contracts, payload/color bindings, child
  definition/plan/export bindings, and terminal-delivery requirements;
- for every pure route, the exact action implementation descriptor, firer
  descriptor, `WorkflowIntegrationManifestIdentity`, authoritative input/source
  mapping, and transition-to-implementation binding;
- for every effectful route, the exact lifecycle implementation descriptor,
  integration manifest, authoritative request/source mapping, and transition-
  to-implementation binding;
- compiler identity/version and every semantic mapping descriptor.

The implementation descriptor and manifest select semantic code. Deployment
bindings separately select location, worker/environment instance, authority,
and provider resources, but must content-bind the plan-selected descriptor and
manifest and cannot substitute another semantic implementation.

A caller-supplied plan label, opaque registry key, or nominal child plan string
is insufficient. Changing any semantic closure item changes the plan identity.
Plan/profile reconstruction uses the retained plan/profile/implementation/source
mappings and never a current registry default. Task-result/evidence replay
reconstructs from retained exact result/evidence references and durable
correlation evidence without invoking owner code; invoking a retained owner
implementation is a new execution or attempt, not replay.

## Dependency and authority rules

- Future source/definition/DTO modules import neither Workflow execution,
  persistence, CPN implementation, nor owner packages.
- Workflow execution and persistence may depend on the future SDK contract, not
  conversely.
- Owners keep direct typed APIs authoritative and initially adapt outward.
- Workflow never imports Simulations or Ingestion, parses or remints owner
  identities, or interprets owner payload semantics.
- A Task source, definition, instance, plan, binding, handler, firer, provider,
  invocation, occurrence, attempt, result, child target, child Workflow run, and terminal
  delivery are never aliases.
- Runtime success never implies owner, scientific, publication, or human
  acceptance.

## Compatibility and promotion gates

Before implementation or promotion, the candidate requires:

1. exact Simulations and Ingestion owner review of this document;
2. a complete SDK dependency-closure and nominal-conversion decision;
3. canonical serialization and identity profiles for every promoted record;
4. adversarial construction, repeated-definition-access object identity,
   subclass constructor/property override, subclass-added field/`__dict__`/
   nonempty-slot/dataclass/attrs state, `__new__`/`__setattr__`/`__delattr__`
   replacement, changing declarative input, attempted I/O hook, mutable
   collection/record return, bounds, cycle, input/output/evidence role coverage,
   missing/extra/orphan output role, cardinality/ordinal coverage, duplicate and
   ordering policy, identity self-reference or substitution, retry/recurrence,
   replay/owner-non-reinvocation, and DTO-correlation vectors;
5. proof that SDK `0.1.0a1` bytes, identities, imports, and public inventory are
   unchanged; and
6. separate implementation authorization.

Ingestion's missing combined A-to-B adapter and strict A/B codecs block an
Ingestion implementation and byte-parity claim, not this generic contract
review. Effectful execution, actual child lifecycle, terminal delivery,
cancellation, containment, migration, owner adoption, release, and deployment
remain separately gated.
