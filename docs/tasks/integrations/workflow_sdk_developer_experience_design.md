# Workflow SDK developer-experience design

## Status and authority boundary

**Status: historical draft design artifact for exact Simulations and Ingestion review.**

The current unreleased implementation supersedes this draft's physical paths and
flat `projectkoios.workflow.sdk.child_run` proposal. The semantic source lives at
`python/src/projectkoios/workflow/sdk/workflow/child/`, with source-mirrored
tests at `python/tests/projectkoios/workflow/sdk/workflow/child/`. Compile-time
child Task composition is represented by each SDK Task's immutable parent-local child mapping.
Child-run command admission now consumes the immutable source `Workflow`, its
`TaskContentIdentity`, constructor and method boundaries, and boundary port
names. The obsolete definition, definition-revision, port-declaration, and
private identity-preimage models described below have been removed. The
historical paths and mechanics below remain unchanged as evidence of the
reviewed proposal, not as current architecture.

This artifact is governed by the accepted documentation-only request:

| Item | Exact value |
| --- | --- |
| Request path | `/Users/eugene/worktrees/projectkoios-workflow-sdk-developer-experience-plan/docs/tasks/integrations/workflow_sdk_developer_experience_bounded_request.md` |
| Request SHA-256 | `ccca00222dbe0299c19d7a7c2462585223ee58cab3df18e398ac7596ed121204` |
| Design branch | `work/workflow-sdk-developer-experience-design` |
| Design worktree | `/Users/eugene/worktrees/projectkoios-workflow-sdk-developer-experience-design` |
| Exact base | `0b6685ef6e6a3138c8cfcb08e60b7397b4b19bb8` |
| Sole allowed path | `docs/tasks/integrations/workflow_sdk_developer_experience_design.md` |
| Candidate SDK distribution | unreleased `projectkoios-workflow-sdk==0.2.0a1` |
| Frozen carried contract | `WORKFLOW_SDK_VERSION == "0.1.0a1"` |

This artifact authorizes no SDK edit, test edit, staging, checkpoint, commit,
push, merge, promotion, adoption, runtime action, release, or deployment. All
proposed implementation slices remain separately gated.

Canonical terms remain **Workflow-backed Task**, **child Workflow run**, and
Python **`ChildRun`**.

## Decision summary

Choose a use-case-oriented `projectkoios.workflow.sdk.child_run` package with:

- an empty pre-promotion package namespace;
- explicit candidate leaf modules for shared structure, creation, and query-only
  observation;
- immutable command-bound and query-bound result constructors that remove
  clerical correlation copying without deriving evidence;
- checked ABC-to-closed-union narrowing bridges for owner-usable strict
  exhaustiveness;
- owner-side nominal closure factories that compose dependencies under the exact
  sealed port namespace without globals or SDK callable injection;
- private identity-profile, canonical JSON, validation, port-sealing, and codec
  modules; and
- no compatibility facade for the unreleased monolithic candidate.

Do not choose a flat feature-module layout or retain all public records in one
module. Do not export the DTO inventory from a package `__init__.py`.

The accepted Slice 4 semantic state, identities, canonical bytes, exact-type
validation, closed result families, correlation checks, and sealed nominal ABCs
remain unchanged. Python module names for unreleased candidate classes may
change deliberately; those names are not canonical identity material.

## Owner journeys and touched candidate objects

| Journey | Required candidate objects | Required external nominal values | Private mechanics visible? |
| --- | --- | --- | --- |
| Implement creator port | `ChildRunCreator`, `ChildRunCreateCommand`, `ChildRunCreateResult`, `ChildRunCreateResults`, `ChildRunCreatorDeploymentBinding` | deployment binding and nominal owner action supplied through an owner-side closure factory | No |
| Return creator success | bound `ChildRunCreateResults`, `WorkflowRunIdentity`, `WorkflowNetInstanceIdentity`, `WorkflowRetainedObservationReferenceIdentity` | actual child run, actual net instance, retained observation | No |
| Return creator non-success | bound `ChildRunCreateResults`; conflict records or diagnostic codes and retained observation as required | explicit evidence/codes | No |
| Implement registry observer | `ChildRunRegistryObserver`, `ChildRunObserveQuery`, `ChildRunObserveResult`, `ChildRunObserveResults` | authoritative observation values supplied by owner implementation | No |
| Return exact observation | bound `ChildRunObserveResults`, complete `ChildRunRuntimeRelation`, observed snapshot, retained observation | exact relation and observation evidence | No |
| Return other observation | bound `ChildRunObserveResults`; conflict records, codes, snapshot, and retained observation as applicable | explicit evidence/codes | No |
| Exhaustively consume create result | `ChildRunCreateResult`, `ChildRunCreateOutcome`, `narrow_child_run_create_result`, and six concrete variants from `creation` | None | No |
| Exhaustively consume observe result | `ChildRunObserveResult`, `ChildRunObserveOutcome`, `narrow_child_run_observe_result`, and five concrete variants from `observation` | None | No |
| Construct platform command | creation records plus structural admissions/exports, exact `WorkflowDefinition`, and exact deployment binding | all accepted authority and correlation identities | No |
| Encode/decode conformance records | no supported candidate object; private test/architecture code imports private codec | exact reconstruction context | Yes, private evidence only |

The first six are owner-facing journeys. Platform construction and private
codec conformance are not simplified by hiding required identity, definition,
plan, authority, admission, export, or reconstruction context.

## Chosen candidate namespace tree

```text
projectkoios.workflow.sdk
├── __init__.py                         # frozen 0.1.0a1 root only
├── definitions.py                      # carried candidate definitions
├── identities.py                       # deliberate nominal identity namespace
├── payloads.py                         # carried payload/reference records
└── child_run/
    ├── __init__.py                     # empty candidate namespace before promotion
    ├── structure.py                    # shared immutable structural records
    ├── creation.py                     # create command/results/factory/port/binding
    ├── observation.py                  # observe query/results/factory/port
    ├── _json.py                        # JSON aliases, bounds, load/canonical bytes
    ├── _identity_profiles.py           # field projections and content identities
    ├── _port_sealing.py                # exact nominal port metaclass enforcement
    ├── _validation.py                  # generic exact-type/bound validation
    └── _codec/
        ├── __init__.py                 # private, empty namespace
        ├── _types.py                   # record-specific TypedDicts only
        ├── _records.py                 # terminal concrete full-record union
        ├── _encoding.py                # nominal record/identity encoders
        └── _decoding.py                # exact-key parsers and nominal decoders
```

There is no `projectkoios.workflow.sdk.child_run.py` forwarding file. Python
cannot contain both that module and the package at the same path, and there is
no consumer whose old import requires a shim.

## Why this layout is chosen

### Chosen: use-case modules under a `child_run` package

This layout matches the two owner capabilities and keeps shared structural
evidence explicit. A creator implementer can remain in `creation`; an observer
implementer can remain in `observation` plus `structure` when it handles a
relation or conflict. Codec mechanics cannot dominate discovery. The empty
package root prevents the new package from becoming an inventory dump.

The package boundary also gives private codec mechanics enough structure to
retain concrete TypedDict and nominal encoder/decoder types without returning
them to a 3,500-line module.

### Rejected: flat feature modules at SDK root

Examples include `child_run_creation.py`, `child_run_observation.py`, and
`child_run_structure.py` beside every existing SDK module. This avoids one
package level but pollutes SDK discovery, makes private helper naming harder to
read, and scatters one bounded domain across the global module namespace. It
also invites unrelated root re-exports.

### Rejected: retain public records together and extract only private mechanics

This would reduce the current file substantially but still place structural
records, two result families, two owner ports, and both owner journeys in one
public candidate module. It does not solve result-family discovery or allow the
creation and observation surfaces to evolve independently under separate
review. File length would improve while composition would remain weak.

## Exact mapping from Slice 4 objects to homes

| Accepted Slice 4 object | Proposed exact home | Reason |
| --- | --- | --- |
| `ChildRunAdmittedInput` | `child_run.structure` | shared immutable command structure |
| `ChildRunExportDeclaration` | `child_run.structure` | shared immutable command structure |
| `ChildRunRuntimeRelation` | `child_run.structure` | shared creator/observer structural evidence |
| `ChildRunConflictObservation` | `child_run.structure` | shared creator/observer structural evidence |
| `ChildRunCreatorDeploymentBinding` | `child_run.creation` | creator implementation/deployment concern |
| `ChildRunCreateCommand` | `child_run.creation` | creator request aggregate |
| `ChildRunCreateResult` | `child_run.creation` | closed creator result base |
| `ChildRunCreated` | `child_run.creation` | creator result variant |
| `ChildRunCreateExactExisting` | `child_run.creation` | creator result variant |
| `ChildRunCreateConflict` | `child_run.creation` | creator result variant |
| `ChildRunCreateRejected` | `child_run.creation` | creator result variant |
| `ChildRunCreateIndeterminate` | `child_run.creation` | creator result variant |
| `ChildRunCreateError` | `child_run.creation` | creator result variant |
| `ChildRunCreator` | `child_run.creation` | creator nominal owner port |
| private `_CREATE_RESULT_TYPES` | `child_run.creation` | single exact runtime create-variant tuple shared by port enforcement, narrowing, and terminal codec imports |
| new `ChildRunCreateResults` | `child_run.creation` | command-bound deterministic result constructor |
| renamed public candidate `ChildRunCreateOutcome` | `child_run.creation` | owner-usable closed static union of the six exact variants |
| new `narrow_child_run_create_result` | `child_run.creation` | checked ABC-to-union static narrowing bridge |
| `ChildRunObserveQuery` | `child_run.observation` | observer query aggregate |
| `ChildRunObserveResult` | `child_run.observation` | closed observer result base |
| `ChildRunObservedExactExisting` | `child_run.observation` | observer result variant |
| `ChildRunObservedAbsent` | `child_run.observation` | observer result variant |
| `ChildRunObservedConflict` | `child_run.observation` | observer result variant |
| `ChildRunObserveIndeterminate` | `child_run.observation` | observer result variant |
| `ChildRunObserveError` | `child_run.observation` | observer result variant |
| `ChildRunRegistryObserver` | `child_run.observation` | observer nominal owner port |
| private `_OBSERVE_RESULT_TYPES` | `child_run.observation` | single exact runtime observe-variant tuple shared by port enforcement, narrowing, and terminal codec imports |
| new `ChildRunObserveResults` | `child_run.observation` | query-bound deterministic result constructor |
| renamed public candidate `ChildRunObserveOutcome` | `child_run.observation` | owner-usable closed static union of the five exact variants |
| new `narrow_child_run_observe_result` | `child_run.observation` | checked ABC-to-union static narrowing bridge |
| current `CreateResultValue` | DX-1 private `_ChildRunCreateRecord` in `_codec._records`; DX-2 public candidate `ChildRunCreateOutcome` in `creation` | codec union remains private while owner narrowing gains an explicit leaf alias; former spelling has no compatibility obligation |
| current `ObserveResultValue` | DX-1 private `_ChildRunObserveRecord` in `_codec._records`; DX-2 public candidate `ChildRunObserveOutcome` in `observation` | codec union remains private while owner narrowing gains an explicit leaf alias; former spelling has no compatibility obligation |
| current `ChildRunRecord` | private alias in `child_run._codec._records` | terminal full-record codec union importing concrete records |
| recursive `JsonValue` / `JsonObject` and document byte/depth bounds | `child_run._json` | one private untrusted JSON boundary owner |
| record-specific TypedDicts | `child_run._codec._types` | private exact-key boundary shapes importing JSON aliases only |
| identity encoder/decoder ABCs and concrete implementations | `_codec._encoding` / `_codec._decoding` | private nominal codec mechanics |
| decoder factory | `child_run._codec._decoding` | private explicit discriminant dispatch |
| canonical byte/load helpers | `child_run._json` | private bounded untrusted JSON boundary |
| content-identity projections | `child_run._identity_profiles` | private deterministic semantic projections |
| generic exact validators and bounds | `child_run._validation` | private reusable validation |
| `_ChildPortMeta` and hook/property shape checks | `child_run._port_sealing` | private runtime contract enforcement |

All Slice 4 nominal identity classes remain in
`projectkoios.workflow.sdk.identities`. They are not duplicated into child-run
modules.

## Exact internal dependency graph

Arrows mean “imports from,” including type-annotation imports. The uniform
`from __future__ import annotations` is allowed and omitted from the graph. No
`TYPE_CHECKING` block or local import may hide an edge.

| Source module | Exact child-run imports | Exact carried SDK/Mothership imports | Exact standard-library roots |
| --- | --- | --- | --- |
| `child_run.__init__` | none | none | none |
| `child_run.structure` | `_identity_values`, `_validation` | `definitions`, `identities`, `payloads` | `dataclasses` |
| `child_run.creation` | `structure`, `_identity_values`, `_port_sealing`, `_validation` | `definitions`, `identities` | `abc`, `dataclasses`, `typing` |
| `child_run.observation` | `structure`, `_identity_values`, `_port_sealing`, `_validation` | `identities` | `abc`, `dataclasses`, `typing` |
| `child_run._json` | none | `projectkoios.serialization.mapping_json`, `projectkoios.serialization.typed_values` | `collections`, `typing` |
| `child_run._validation` | none | `_task_contract_validation`, `_validation` | `collections` |
| `child_run._identity_preimages` | `_json`, `_validation` | `identities` | `hashlib` |
| `child_run._identity_values` | `_identity_preimages`, `_json` | `definitions`, `identities`, `payloads` | none |
| `child_run._port_sealing` | none | none | `abc`, `inspect`, `types`, `typing` |
| `child_run._codec.__init__` | none | none | none |
| `child_run._codec._types` | `_json` | none | `typing` |
| `child_run._codec._records` | `structure`, `creation`, `observation` | none | `typing` |
| `child_run._codec._encoding` | `_json`, `_identity_values`, `_types`, `_records`, `structure`, `creation`, `observation` | none | `abc`, `typing` |
| `child_run._codec._decoding` | `_json`, `_validation`, `_identity_preimages`, `_types`, `_records`, `structure`, `creation`, `observation` | `definitions`, `identities`, `payloads` | `abc`, `dataclasses`, `typing` |

Ownership is exact:

- `_json` alone owns `JsonValue`, `JsonObject`, document byte/depth bounds, and
  candidate float rejection while delegating canonical UTF-8 mapping loading,
  emission, and duplicate-key rejection to the Mothership serialization
  foundation;
- `_validation` owns semantic tuple/count/code/lexical bounds and delegates only
  to the carried task-contract/general validation modules;
- `_identity_preimages` owns all child-run semantic preimage validation and
  field projection, while `_identity_values` owns SHA-256 domain hashing and
  construction of record-derived identity values;
- `_codec._types` owns only record-specific TypedDict shapes and imports JSON
  aliases from `_json`;
- `creation` alone owns `_CREATE_RESULT_TYPES`, and `observation` alone owns
  `_OBSERVE_RESULT_TYPES`; each port template and checked narrowing bridge uses
  its local tuple;
- `_codec._records` owns only terminal `_ChildRunCreateRecord`,
  `_ChildRunObserveRecord`, and `ChildRunRecord` codec unions; it imports and
  reuses the two exact tuple objects from their owner modules rather than
  duplicating them, and it may import all three candidate DTO modules because
  none imports `_codec`; and
- `_codec._decoding` imports `_validation` for collection preflight before any
  nested expansion.

The topological layers are: (`_json`, `_validation`, `_port_sealing`), then
`_identity_preimages`, then `_identity_values`, then `structure`, then
(`creation`, `observation`), then (`_codec._types`, `_codec._records`), then
(`_codec._encoding`, `_codec._decoding`). Initializers import no candidate
symbol. This is acyclic.

DX-1 architecture evidence must parse every import with `ast`, normalize
relative modules, include type-only imports, and compare the actual per-file
edge sets for exact equality with this table. It must reject every local import,
`TYPE_CHECKING` import block, undeclared standard-library root, undeclared
carried SDK edge, dynamic import, import-by-name, registry lookup, and module
reflection. An allowed-superset check is insufficient.

## Exact pre-promotion direct-import surface

This is the only surface for implementation gates 1–3.

| Module | Exact pre-promotion `__all__` | Explicit candidate names used by tests/docs |
| --- | --- | --- |
| `projectkoios.workflow.sdk` | `['WORKFLOW_SDK_CONTRACT_ID', 'WORKFLOW_SDK_VERSION']` | the same frozen constants only |
| `projectkoios.workflow.sdk.child_run` | `()` | none |
| `child_run.structure` | `()` | `ChildRunAdmittedInput`, `ChildRunExportDeclaration`, `ChildRunRuntimeRelation`, `ChildRunConflictObservation` |
| `child_run.creation` | `()` | `ChildRunCreatorDeploymentBinding`, `ChildRunCreateCommand`, `ChildRunCreateResult`, `ChildRunCreated`, `ChildRunCreateExactExisting`, `ChildRunCreateConflict`, `ChildRunCreateRejected`, `ChildRunCreateIndeterminate`, `ChildRunCreateError`, `ChildRunCreateOutcome`, `narrow_child_run_create_result`, `ChildRunCreateResults`, `ChildRunCreator` |
| `child_run.observation` | `()` | `ChildRunObserveQuery`, `ChildRunObserveResult`, `ChildRunObservedExactExisting`, `ChildRunObservedAbsent`, `ChildRunObservedConflict`, `ChildRunObserveIndeterminate`, `ChildRunObserveError`, `ChildRunObserveOutcome`, `narrow_child_run_observe_result`, `ChildRunObserveResults`, `ChildRunRegistryObserver` |
| every private child-run module | `()` | private conformance tests only where required |

Every example labels these **unreleased candidate direct imports**. None is a
supported public API, compatibility promise, production recommendation, or
owner-adoption requirement. The table is the terminal direct-import surface
after DX-2 and during DX-3. During DX-1, the exact only difference is that
`ChildRunCreateResults`, `ChildRunObserveResults`, `ChildRunCreateOutcome`,
`ChildRunObserveOutcome`, and the two narrowing functions do not yet exist; all
`__all__` states and every other listed name are unchanged.

## Optional gate-4 promoted-surface proposal

This table is a proposal only. Gates 1–3 must not implement it.

| Namespace | Proposed exact promoted symbols | Journey justification |
| --- | --- | --- |
| SDK package root | no additions; retain exact frozen two-name list | avoid turning the root into a cross-domain dump and preserve frozen alpha |
| `child_run` package root | `ChildRunCreator`, `ChildRunCreateResults`, `ChildRunRegistryObserver`, `ChildRunObserveResults` | four cohesive owner entry points: implement and construct results for each capability |
| `child_run.structure` | `ChildRunAdmittedInput`, `ChildRunExportDeclaration`, `ChildRunRuntimeRelation`, `ChildRunConflictObservation` | advanced platform construction and exhaustive structural evidence handling |
| `child_run.creation` | the exact thirteen candidate names in the pre-promotion table | typed creator implementation, checked narrowing, construction, return, and exhaustive matching |
| `child_run.observation` | the exact eleven candidate names in the pre-promotion table | typed observer implementation, checked narrowing, return, and exhaustive matching |
| private modules | none; exact empty tuples | codec, validation, identity-preimage, and sealing mechanics are not owner APIs |

The package-root proposal is deliberately four composed entry points, not all
28 leaf candidate names. Concrete variants remain discoverable in their
use-case module.
The package root would re-export those four only after a separate promotion
request approves stability, version signaling, documentation, release, and
adoption policy. Gate 4 may reject this table entirely.

## Composed result-construction objects

### Common rules

`ChildRunCreateResults` and `ChildRunObserveResults` are frozen, slotted,
keyword-only records. Their sole stored field is one exact built-in candidate
command/query type. Construction rejects subclasses, lookalikes, mappings,
callables, modules, classes, and wrong-family values before any method can run.

They perform deterministic in-memory construction only. They do not invoke a
port, create or observe a run, load a payload, access a registry, issue an
identity or authority, retain evidence, perform I/O, consult ambient state, or
catch owner exceptions.

Each method uses keyword-only parameters. It exact-validates caller inputs,
constructs/adopts nested structural evidence as specified, calls the existing
exact result constructor, and returns that exact nominal result variant. The
existing port template then independently revalidates result family and
correlation after the owner hook returns.

### Exact owner-usable closed unions and narrowing bridges

The accepted runtime port signatures remain exactly
`ChildRunCreateResult`/`ChildRunObserveResult`. Runtime metaclass sealing does
not make those ABCs statically exhaustive, so each leaf module adds one
owner-usable candidate union and one checked bridge:

```python
ChildRunCreateOutcome = (
    ChildRunCreated
    | ChildRunCreateExactExisting
    | ChildRunCreateConflict
    | ChildRunCreateRejected
    | ChildRunCreateIndeterminate
    | ChildRunCreateError
)


def narrow_child_run_create_result(
    *, result: ChildRunCreateResult
) -> ChildRunCreateOutcome: ...
```

```python
ChildRunObserveOutcome = (
    ChildRunObservedExactExisting
    | ChildRunObservedAbsent
    | ChildRunObservedConflict
    | ChildRunObserveIndeterminate
    | ChildRunObserveError
)


def narrow_child_run_observe_result(
    *, result: ChildRunObserveResult
) -> ChildRunObserveOutcome: ...
```

The create bridge checks `type(result)` against creation-owned
`_CREATE_RESULT_TYPES`; the observe bridge checks against observation-owned
`_OBSERVE_RESULT_TYPES`. These are the same tuple objects their final port
templates use and terminal `_codec._records` imports; no second closure list is
defined. Unsupported subclasses, lookalikes, other
families, mappings, and arbitrary objects raise `TypeError`. Its implementation
may use `typing.cast` only after that exact runtime proof; owner code uses no
cast, private import, `Any`, or ignore. The bridge performs no construction,
correlation change, hook invocation, or effect. The public candidate alias is a
static union only and does not replace the nominal ABC runtime interface.

### Exact `ChildRunCreateResults` signatures

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateResults:
    command: ChildRunCreateCommand

    def created(
        self,
        *,
        actual_child_run_identity: WorkflowRunIdentity,
        actual_child_net_instance_identity: WorkflowNetInstanceIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreated: ...

    def exact_existing(
        self,
        *,
        actual_child_run_identity: WorkflowRunIdentity,
        actual_child_net_instance_identity: WorkflowNetInstanceIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateExactExisting: ...

    def conflict(
        self,
        *,
        conflicts: tuple[ChildRunConflictObservation, ...],
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateConflict: ...

    def rejected(
        self,
        *,
        reason_codes: tuple[str, ...],
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateRejected: ...

    def indeterminate(
        self,
        *,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateIndeterminate: ...

    def error(
        self,
        *,
        failure_codes: tuple[str, ...],
    ) -> ChildRunCreateError: ...

    def error_with_observation(
        self,
        *,
        failure_codes: tuple[str, ...],
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateError: ...
```

The two create-error methods prevent omission from being misclassified as an
explicit caller value. `error` sets the observation reference to exactly `None`;
`error_with_observation` requires an exact retained reference.

`created` and `exact_existing` first construct an exact
`ChildRunRuntimeRelation`. The actual run and net-instance identities are
explicit. Every other relation field is copied from the bound command. No
creator helper accepts an already-correlated command field for the caller to
repeat.

### Create relation field-source table

| Relation output field | Exact source category | Exact source/constraint |
| --- | --- | --- |
| `identity` | `COMPUTED_BY_EXACT_RECORD_CONSTRUCTOR` | canonical relation identity after all fields validate |
| `creation_request_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `parent_workflow_run_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command; must differ from actual child run |
| `parent_task_invocation_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `parent_task_occurrence_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `preallocated_child_target_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `actual_child_run_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact `WorkflowRunIdentity`; never derived |
| `actual_child_net_instance_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact `WorkflowNetInstanceIdentity`; never derived |
| `child_definition_revision_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `child_execution_plan_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `child_subject_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `contract_version` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |

The completed relation is then admitted to the result constructor as
`EXACT_PREVALIDATED_STRUCTURAL_EVIDENCE`. No field is read from ambient state.

### Create-result field-source table

Every create variant includes these common rows:

| Output field | Exact source category | Exact source/constraint |
| --- | --- | --- |
| `identity` | `COMPUTED_BY_EXACT_RECORD_CONSTRUCTOR` | exact variant canonical identity only |
| `command_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command identity |
| `creation_dispatch_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `creation_request_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `parent_workflow_run_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `parent_task_invocation_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `parent_task_occurrence_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `preallocated_child_target_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |
| `contract_version` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound command |

Variant-specific rows are exact:

| Method / result variant | Output field | Exact source category | Exact source/constraint |
| --- | --- | --- | --- |
| `created` / `ChildRunCreated` | `relation` | `EXACT_PREVALIDATED_STRUCTURAL_EVIDENCE` | relation built and validated from the preceding exact relation table |
| `created` / `ChildRunCreated` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained reference; never derived |
| `exact_existing` / `ChildRunCreateExactExisting` | `relation` | `EXACT_PREVALIDATED_STRUCTURAL_EVIDENCE` | relation built and validated from the preceding exact relation table |
| `exact_existing` / `ChildRunCreateExactExisting` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained reference; never derived |
| `conflict` / `ChildRunCreateConflict` | `conflicts` | `EXACT_PREVALIDATED_STRUCTURAL_EVIDENCE` | exact tuple of exact conflict records, bounded/sorted/unique/demonstrable |
| `conflict` / `ChildRunCreateConflict` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained reference; never derived |
| `rejected` / `ChildRunCreateRejected` | `reason_codes` | `EXPLICIT_CALLER_VALIDATED_VALUE` | exact tuple of exact strings; accepted lexical/count/order/unique validation |
| `rejected` / `ChildRunCreateRejected` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained reference; never derived |
| `indeterminate` / `ChildRunCreateIndeterminate` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained reference; never derived |
| `error` / `ChildRunCreateError` | `failure_codes` | `EXPLICIT_CALLER_VALIDATED_VALUE` | exact tuple of exact strings; accepted lexical/count/order/unique validation |
| `error` / `ChildRunCreateError` | `observation_reference_identity` | `FORBIDDEN_TO_DERIVE` | set exactly `None` by the no-observation method |
| `error_with_observation` / `ChildRunCreateError` | `failure_codes` | `EXPLICIT_CALLER_VALIDATED_VALUE` | exact tuple of exact strings; accepted lexical/count/order/unique validation |
| `error_with_observation` / `ChildRunCreateError` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained reference; never derived |

A creator result helper is `FORBIDDEN_TO_DERIVE` actual runtime identities,
conflicts, diagnostic codes, and retained observation references. It may compute
only record identities through exact accepted constructors.

### Exact `ChildRunObserveResults` signatures

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObserveResults:
    query: ChildRunObserveQuery

    def exact_existing(
        self,
        *,
        relation: ChildRunRuntimeRelation,
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObservedExactExisting: ...

    def absent(
        self,
        *,
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObservedAbsent: ...

    def conflict(
        self,
        *,
        conflicts: tuple[ChildRunConflictObservation, ...],
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObservedConflict: ...

    def indeterminate(
        self,
        *,
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObserveIndeterminate: ...

    def error(
        self,
        *,
        failure_codes: tuple[str, ...],
    ) -> ChildRunObserveError: ...

    def error_with_observation(
        self,
        *,
        failure_codes: tuple[str, ...],
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObserveError: ...
```

There are two error methods so no invalid partially present optional evidence
can be represented at the helper boundary. `error` sets the source, snapshot,
and observation reference to exactly `None`. `error_with_observation` copies
the bound query source and requires explicit snapshot and retained reference.

### Observe-result field-source table

Every observe variant includes these common rows:

| Output field | Exact source category | Exact source/constraint |
| --- | --- | --- |
| `identity` | `COMPUTED_BY_EXACT_RECORD_CONSTRUCTOR` | exact variant canonical identity only |
| `query_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query identity |
| `creation_request_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query |
| `preallocated_child_target_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query |
| `contract_version` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query |

Variant-specific rows are exact:

| Method / result variant | Output field | Exact source category | Exact source/constraint |
| --- | --- | --- | --- |
| `exact_existing` / `ChildRunObservedExactExisting` | `relation` | `EXACT_PREVALIDATED_STRUCTURAL_EVIDENCE` | complete caller-supplied exact relation; never reconstructed from query |
| `exact_existing` / `ChildRunObservedExactExisting` | `registry_source_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query source |
| `exact_existing` / `ChildRunObservedExactExisting` | `observed_registry_snapshot_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact observed snapshot; if query requested one, must equal it |
| `exact_existing` / `ChildRunObservedExactExisting` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained observation; never derived |
| `absent` / `ChildRunObservedAbsent` | `registry_source_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query source |
| `absent` / `ChildRunObservedAbsent` | `observed_registry_snapshot_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact observed snapshot; requested-snapshot correlation enforced |
| `absent` / `ChildRunObservedAbsent` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained observation; never derived |
| `conflict` / `ChildRunObservedConflict` | `conflicts` | `EXACT_PREVALIDATED_STRUCTURAL_EVIDENCE` | exact tuple of exact conflict records, bounded/sorted/unique/demonstrable |
| `conflict` / `ChildRunObservedConflict` | `registry_source_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query source |
| `conflict` / `ChildRunObservedConflict` | `observed_registry_snapshot_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact observed snapshot; requested-snapshot correlation enforced |
| `conflict` / `ChildRunObservedConflict` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained observation; never derived |
| `indeterminate` / `ChildRunObserveIndeterminate` | `registry_source_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query source |
| `indeterminate` / `ChildRunObserveIndeterminate` | `observed_registry_snapshot_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact observed snapshot; requested-snapshot correlation enforced |
| `indeterminate` / `ChildRunObserveIndeterminate` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained observation; never derived |
| `error` / `ChildRunObserveError` | `failure_codes` | `EXPLICIT_CALLER_VALIDATED_VALUE` | exact tuple of exact strings; accepted lexical/count/order/unique validation |
| `error` / `ChildRunObserveError` | `registry_source_identity` | `FORBIDDEN_TO_DERIVE` | set exactly `None` |
| `error` / `ChildRunObserveError` | `observed_registry_snapshot_identity` | `FORBIDDEN_TO_DERIVE` | set exactly `None` |
| `error` / `ChildRunObserveError` | `observation_reference_identity` | `FORBIDDEN_TO_DERIVE` | set exactly `None` |
| `error_with_observation` / `ChildRunObserveError` | `failure_codes` | `EXPLICIT_CALLER_VALIDATED_VALUE` | exact tuple of exact strings; accepted lexical/count/order/unique validation |
| `error_with_observation` / `ChildRunObserveError` | `registry_source_identity` | `COPIED_FROM_BOUND_COMMAND_OR_QUERY` | bound query source |
| `error_with_observation` / `ChildRunObserveError` | `observed_registry_snapshot_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact observed snapshot; requested-snapshot correlation enforced |
| `error_with_observation` / `ChildRunObserveError` | `observation_reference_identity` | `EXPLICIT_CALLER_NOMINAL_VALUE` | exact retained observation; never derived |

An observer helper is `FORBIDDEN_TO_DERIVE` a relation, conflict, snapshot,
retained observation reference, or failure code. A query has insufficient fields
to reconstruct the relation and is never treated as observation evidence.

## Exact validation timing

| Stage | Required validation | Effect boundary |
| --- | --- | --- |
| ABC-to-union narrowing | exact `type(result)` membership in the corresponding closed concrete variant tuple | after an actual port return for the owner journey; no construction, hook, correlation mutation, or effect |
| Result-object binding | exact built-in `ChildRunCreateCommand` or `ChildRunObserveQuery`; reject subclass/lookalike/mapping/list/callable/module/class/property/descriptor | before storing bound value; no owner hook or method effect |
| Method entry | exact nominal identities, exact tuple container, exact member classes, exact strings, accepted bounds/lexical/order/uniqueness | before nested or result construction |
| Creator relation construction | copy only enumerated command fields; validate actual run/net identities, parent/child inequality, all relation invariants; compute only canonical relation identity | before create-result construction |
| Structural evidence admission | exact `ChildRunRuntimeRelation` or exact tuple of `ChildRunConflictObservation`; revalidate accepted correlation, bound, sort, uniqueness, and demonstrability rules | before result construction |
| Result construction | invoke the existing exact nominal variant constructor; compute only canonical result identity | before returning helper method |
| Owner hook return | existing final port template checks exact closed family and every accepted command/query/result correlation | after hook exactly once; owner exception still propagates unchanged |

No helper catches an owner exception or transforms one result family into the
other. Direct result constructors remain valid and retain exact validation; the
helpers are a composed safe path, not the sole construction authority.

## Exact dependency-bearing owner composition

The accepted concrete port namespace has empty slots and permits only the exact
binding property/hook members. Dependency-bearing owner composition therefore
uses an owner-side closure class factory. It does not use module globals,
mutable registries, SDK service location, command-carried services, decorators,
or an SDK object accepting an arbitrary callable.

The exact normal Python test-only module
`sdk/tests/child_run_owner_fixture.py` defines nominal owner action ABCs and
result records for examples. It is added in DX-2 and reused unchanged by DX-3.
A plausible production owner may implement those ABCs with immutable objects
that hold its provider client, credentials handle, transport, or test double.
Those owner dependencies never enter an SDK record. Both executable DX test
modules import the declared fixture normally; neither defines a duplicate
nominal fixture type, and no owner repository changes. The fixture's exact
nominal shape is:

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class CreatedChildEvidence:
    run_identity: WorkflowRunIdentity
    net_instance_identity: WorkflowNetInstanceIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity


class SimulationChildAction(ABC):
    __slots__ = ()

    @abstractmethod
    def create_child(
        self, *, command: ChildRunCreateCommand
    ) -> CreatedChildEvidence: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class ObservedExactEvidence:
    relation: ChildRunRuntimeRelation
    snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity


class SimulationObservationAction(ABC):
    __slots__ = ()

    @abstractmethod
    def observe_exact(
        self, *, query: ChildRunObserveQuery
    ) -> ObservedExactEvidence: ...
```

These are owner-test objects, not SDK proposals. They use nominal ABCs rather
than structural protocols or callable fields. The same fixture module alone
also defines `FakeSimulationProviderClient`, `FakeSimulationChildAction`, and
`FakeSimulationObservationAction`. The two concrete actions are frozen, slotted
records with a required nominal fake-client field; the client holds distinct
test state and returns the exact evidence record. Both test modules import these
same concrete fixtures and nominal bases, defining no replacement ABC, evidence
record, client, or action class. This proves a dependency-bearing object rather
than a module function.

### Creator composition

This is an **unreleased candidate direct-import example**, not production
adoption:

```python
from projectkoios.workflow.sdk.child_run.creation import (
    ChildRunCreateCommand,
    ChildRunCreateResult,
    ChildRunCreateResults,
    ChildRunCreator,
    ChildRunCreatorDeploymentBinding,
)
from child_run_owner_fixture import SimulationChildAction


def compose_simulation_creator(
    *,
    binding: ChildRunCreatorDeploymentBinding,
    action: SimulationChildAction,
) -> ChildRunCreator:
    if type(binding) is not ChildRunCreatorDeploymentBinding:
        raise TypeError("binding must be exact")
    if not isinstance(action, SimulationChildAction):
        raise TypeError("action must implement the nominal owner action")

    class ConfiguredSimulationChildCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return binding

        def _create(
            self, *, command: ChildRunCreateCommand
        ) -> ChildRunCreateResult:
            created = action.create_child(command=command)
            return ChildRunCreateResults(command=command).created(
                actual_child_run_identity=created.run_identity,
                actual_child_net_instance_identity=created.net_instance_identity,
                observation_reference_identity=(
                    created.observation_reference_identity
                ),
            )

    return ConfiguredSimulationChildCreator()
```

The SDK receives neither `action` nor a callable. The owner factory performs
nominal owner-side composition, and the exact ordinary property/hook functions
close over one exact immutable binding and one nominal action object. The class
namespace still contains only `__slots__`, the property, and the hook, so the
accepted metaclass validates and seals it normally.

### Observer composition

```python
from projectkoios.workflow.sdk.child_run.observation import (
    ChildRunObserveQuery,
    ChildRunObserveResult,
    ChildRunObserveResults,
    ChildRunRegistryObserver,
)
from child_run_owner_fixture import SimulationObservationAction


def compose_simulation_observer(
    *, action: SimulationObservationAction
) -> ChildRunRegistryObserver:
    if not isinstance(action, SimulationObservationAction):
        raise TypeError("action must implement the nominal owner action")

    class ConfiguredSimulationChildObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(
            self, *, query: ChildRunObserveQuery
        ) -> ChildRunObserveResult:
            observed = action.observe_exact(query=query)
            return ChildRunObserveResults(query=query).exact_existing(
                relation=observed.relation,
                observed_registry_snapshot_identity=observed.snapshot_identity,
                observation_reference_identity=(
                    observed.observation_reference_identity
                ),
            )

    return ConfiguredSimulationChildObserver()
```

The observer action supplies a complete authoritative relation, snapshot, and
retained observation. The helper does not reconstruct the relation or locate a
registry.

The exact test-only import graph is static:

```text
child_run_owner_fixture
  -> child_run.creation, child_run.observation, child_run.structure, identities

test_child_run_candidate_experience
  -> child_run_owner_fixture
  -> child_run.creation, child_run.observation, child_run.structure, identities

test_child_run_candidate_examples
  -> child_run_owner_fixture
  -> child_run.creation, child_run.observation
```

The fixture is an ordinary checked-in `.py` file. Tests must not synthesize it
through `sys.modules`, an import hook, generated source, a temporary file, or a
registry. Strict MyPy includes it, Ruff checks it, source and installed-wheel
test runs import it normally from the test directory, and wheel inspection
confirms it is not packaged as SDK runtime content.

### Closure identity and lifecycle

- every factory call creates one final concrete class and one instance whose
  ordinary functions strongly retain that call's binding/action closure;
- two calls with different bindings/actions create distinct concrete classes
  and cannot share or overwrite dependency state;
- deleting the returned instance and all owner references makes the closure
  eligible for normal Python collection; no global map retains it;
- the exact deployment binding is supplied externally and returned unchanged;
  the factory neither mints nor rewrites implementation, manifest, deployment,
  environment, authority, or provenance identity;
- `creator_implementation_identity` names the externally reviewed owner
  implementation/factory release, not the ephemeral Python class object's
  address or qualified name;
- local-class module/qualname and pickle behavior are not SDK identity material
  or compatibility promises;
- action/client concurrency, credential lifetime, and shutdown remain explicit
  owner responsibilities outside the SDK; and
- the factory is ordinary trusted owner source, never model-originated data.

DX-2 tests must compose two creators and two observers with distinct immutable
bindings/actions, invoke them interleaved, prove no cross-talk, prove the exact
binding object is returned, prove owner exceptions propagate, and prove no
module-global or registry state. AST evidence must show that the concrete class
namespace remains exact and that captured values occur only as closure free
variables of the required property/hook.

If this owner-side nominal closure pattern is rejected by either owner or fails
strict execution/sealing evidence, the documented source-contract stop condition
is invoked before DX-1. No global/service-locator fallback is allowed.

## Exhaustive result handling from actual ports

Candidate consumers use the checked public candidate narrowing bridge on the
actual ABC-typed port result, then ordinary class patterns:

```python
from typing import assert_never

from projectkoios.workflow.sdk.child_run.creation import (
    ChildRunCreateCommand,
    ChildRunCreateConflict,
    ChildRunCreateError,
    ChildRunCreateExactExisting,
    ChildRunCreateIndeterminate,
    ChildRunCreateRejected,
    ChildRunCreated,
    ChildRunCreator,
    narrow_child_run_create_result,
)


def consume_create(
    *, creator: ChildRunCreator, command: ChildRunCreateCommand
) -> None:
    outcome = narrow_child_run_create_result(
        result=creator.create(command=command)
    )
    match outcome:
        case ChildRunCreated(relation=relation):
            handle_created(relation)
        case ChildRunCreateExactExisting(relation=relation):
            handle_exact_existing(relation)
        case ChildRunCreateConflict(conflicts=conflicts):
            handle_conflict(conflicts)
        case ChildRunCreateRejected(reason_codes=codes):
            handle_rejected(codes)
        case ChildRunCreateIndeterminate(
            observation_reference_identity=reference
        ):
            handle_indeterminate(reference)
        case ChildRunCreateError(failure_codes=codes):
            handle_error(codes)
        case unreachable:
            assert_never(unreachable)
```

```python
from typing import assert_never

from projectkoios.workflow.sdk.child_run.observation import (
    ChildRunObservedAbsent,
    ChildRunObservedConflict,
    ChildRunObservedExactExisting,
    ChildRunObserveError,
    ChildRunObserveIndeterminate,
    ChildRunObserveQuery,
    ChildRunRegistryObserver,
    narrow_child_run_observe_result,
)


def consume_observation(
    *, observer: ChildRunRegistryObserver, query: ChildRunObserveQuery
) -> None:
    outcome = narrow_child_run_observe_result(
        result=observer.observe(query=query)
    )
    match outcome:
        case ChildRunObservedExactExisting(relation=relation):
            handle_exact(relation)
        case ChildRunObservedAbsent():
            handle_absent()
        case ChildRunObservedConflict(conflicts=conflicts):
            handle_conflict(conflicts)
        case ChildRunObserveIndeterminate():
            handle_indeterminate()
        case ChildRunObserveError(failure_codes=codes):
            handle_error(codes)
        case unreachable:
            assert_never(unreachable)
```

Each example imports its bridge, port, command/query, and variants explicitly
from one candidate leaf module. The union alias is the bridge return annotation
and need not be repeated in consumer code. Strict MyPy must prove the final
capture is `Never` with no private import, owner-defined duplicate union,
unchecked cast, ignore, or ABC signature change. Runtime tests start from actual
`creator.create()` and `observer.observe()` returns and prove the bridge rejects
unsupported direct inputs.

## Platform-side command/query construction

Platform construction remains explicit and is not an owner convenience path:

```python
admission = ChildRunAdmittedInput(
    port_declaration_identity=port.identity,
    role=port.role,
    ordinal=0,
    kind=port.kind,
    payload_reference_identity=payload_reference.identity,
    payload_reference=payload_reference,
    provenance_identity=provenance_identity,
    admission_evidence_identity=admission_evidence_identity,
    contract_version="0.2.0a1",
)

command = ChildRunCreateCommand(
    creation_dispatch_identity=creation_dispatch_identity,
    creation_request_identity=creation_request_identity,
    parent_workflow_run_identity=parent_workflow_run_identity,
    parent_task_invocation_identity=parent_task_invocation_identity,
    parent_task_occurrence_identity=parent_task_occurrence_identity,
    preallocated_child_target_identity=preallocated_child_target_identity,
    child_definition_revision_identity=definition.revision_identity,
    child_execution_plan_identity=child_execution_plan_identity,
    child_subject_identity=child_subject_identity,
    admitted_inputs=(admission,),
    export_declarations=export_declarations,
    creator_authority_identity=creator_authority_identity,
    creator_manifest_identity=binding.creator_manifest_identity,
    creator_deployment_binding_identity=binding.identity,
    contract_version="0.2.0a1",
    child_definition=definition,
    creator_deployment_binding=binding,
)

query = ChildRunObserveQuery(
    creation_request_identity=command.creation_request_identity,
    preallocated_child_target_identity=command.preallocated_child_target_identity,
    expected_child_definition_revision_identity=(
        command.child_definition_revision_identity
    ),
    expected_child_execution_plan_identity=command.child_execution_plan_identity,
    registry_observer_authority_identity=registry_observer_authority_identity,
    registry_source_identity=registry_source_identity,
    requested_registry_snapshot_identity=requested_snapshot_identity,
    contract_version=command.contract_version,
)
```

All referenced values remain exact nominal records issued or computed at their
accepted external boundaries. The SDK does not mint authority, provenance,
evidence, deployment, request, target, snapshot, or observation identities.

## Private codec and validation boundary

The following modules are permanently private in this design:

| Module | Responsibility | Explicit prohibitions |
| --- | --- | --- |
| `_json` | recursive JSON aliases, document byte/depth bounds, candidate float rejection, and bounded delegation to Mothership typed canonical mapping load/emit | no DTO dispatch, hashing policy, I/O, paths, clocks, environment |
| `_identity_preimages` | exact semantic preimage validation and projection | no record decoding, hashing, lookup, authority issuance |
| `_identity_values` | SHA-256 domain hashing and content-derived identity computation | no JSON parsing, record decoding, lookup, authority issuance |
| `_validation` | exact built-in type, tuple, lexical, order, uniqueness, semantic cardinality validation | no JSON type ownership, broad object dispatch, or coercion |
| `_port_sealing` | direct concrete subclass namespace/signature/property/finality enforcement | no registration, decorators, callable injection |
| `_codec._types` | record-specific TypedDict shapes importing JSON aliases from `_json` | no concrete DTO union or `dict[str, object]` after boundary |
| `_codec._records` | terminal concrete codec unions; imports/reuses creation-owned and observation-owned exact variant tuples | no tuple duplication, JSON parsing, validation, or import back into candidate DTO modules |
| `_codec._encoding` | nominal encoders and explicit closed-family dispatch | no dynamic `getattr`, reflection, fallback serialization |
| `_codec._decoding` | exact-key parsing, semantic collection preflight, nominal decoders, explicit match factory | no import-by-name, lookup, partially typed record body |

Only the first untrusted JSON value uses the recursive `JsonValue` boundary.
Record-specific exact-key parsing must narrow immediately to concrete TypedDict
shapes. Decoder collection bounds are preflighted before nested expansion.

## Genuine compatibility and migration statement

### Preserved compatibility

A later implementation must preserve exactly:

- all frozen `0.1.0a1` paths, root exports, signatures, validation, canonical
  bytes, and behavior;
- `WORKFLOW_SDK_VERSION == "0.1.0a1"`;
- candidate distribution metadata `0.2.0a1` until separately changed;
- every Slice 1–4 identity domain, semantic field, lexical profile, hard bound,
  result discriminant, and correlation rule, with candidate canonical preimages
  and full records regenerated through the pinned Mothership serialization
  foundation;
- all direct nominal ABC enforcement, hook invocation, exception propagation,
  and post-class sealing behavior; and
- the declarative-only model/LLM cage and absence of runtime authority.

### Deliberately not preserved

No consumer migration shim is required. The former compact candidate JSON
preimages and records are deliberately not preserved: they were unreleased,
were never an adoption-compatible persistence contract, and are replaced by the
pinned Mothership typed canonical mapping representation before promotion.
Python pickle is likewise unsupported for every candidate object; callers must
use the canonical JSON boundary. The following unreleased candidate properties
may change in structural slice 1 and must be recorded explicitly:

- `projectkoios.workflow.sdk.child_run` changes from a module to a package;
- candidate class `__module__`, repr, and pickle spellings move to explicit
  leaf modules;
- private codec imports move under the child-run package; and
- tests switch directly to the chosen candidate and private conformance paths.

No canonical identity or record byte contains a Python module path. Pickle is
not an accepted SDK serialization format. There are no owner consumers to
migrate.

## Testing and artifact plan

### Semantic equivalence

- preserve every existing Slice 4 fixture byte verbatim;
- decode each existing full-record vector through the relocated private codec;
- construct every accepted record through its relocated nominal class;
- require equality of identities and canonical bytes to checkpoint
  `0b6685ef6e6a3138c8cfcb08e60b7397b4b19bb8`;
- retain every malformed, bound, ordering, nominal substitution, correlation,
  ABC bypass, and static import-cage test; and
- compare old-checkpoint and new-candidate vector outputs in isolated processes,
  never by importing both same-named packages into one interpreter.

The structurally changed SDK wheel is not expected to byte-equal the Slice 4 SDK
wheel because member paths and source bytes intentionally change. Its two fresh
builds must byte-equal each other under the accepted fixed timestamp and two hash
seeds. The Workflow wheel is unchanged and must remain byte-identical to
SHA-256 `9f82542ed68f414fd9db94dc80b042c795e7f74de2b4369f7cc540e890c89ba2`.

### Result-construction equivalence

For every helper method:

- compare its returned exact type, fields, identity, and canonical bytes with a
  direct Slice 4 constructor receiving the equivalent exact values;
- reject subclasses, lookalikes, mappings, lists, callables, modules, classes,
  properties, descriptors, wrong-family evidence, wrong nominal identities,
  wrong tuples, unsorted/duplicate/bound violations, and correlation mismatch;
- prove no owner hook runs for invalid command/query input;
- prove each valid owner hook runs exactly once and exceptions propagate;
- prove helpers do not invoke owner hooks;
- prove helper binding cannot be mutated or rebound; and
- prove observation errors cannot represent a partial evidence triple;
- prove create and observe no-evidence error methods set absent evidence exactly
  to `None`, while their with-observation methods require every explicit nominal
  evidence value; and
- prove no omitted default is classified as explicit caller evidence.

### Developer-experience evidence

- execute and strictly typecheck minimal creator and observer examples;
- require no private imports in owner examples;
- require at most two documented candidate modules per owner implementation
  file;
- typecheck exhaustive result matching from actual ABC-typed
  `creator.create()` and `observer.observe()` returns through the checked
  candidate narrowing functions and `assert_never`, with no private/local union,
  unchecked owner cast, ignore, or ABC signature change;
- import the declared `sdk/tests/child_run_owner_fixture.py` as a normal static
  test module in source and installed-wheel test runs, assert both test modules
  see the same nominal ABC/class objects, assert each imported concrete action
  passes `isinstance` against its fixture-owned ABC, and reject duplicate
  fixture definitions, runtime module synthesis, import hooks, generation, or
  undeclared fixture paths;
- execute two interleaved closure-composed creators and observers with distinct
  nominal dependency objects and immutable bindings, proving no globals,
  registry, cross-talk, rebinding, or hidden SDK callable admission;
- inspect closure free variables, exact concrete class namespaces, binding
  provenance, exception propagation, and object release after owner references
  are dropped;
- assert the port templates, narrowing functions, and terminal codec module all
  reference the exact same owner-module variant tuple objects, with no duplicate
  tuple literal;
- inspect IDE/static symbol discovery through exact candidate import tests;
- verify package and leaf `__all__` remain empty in gates 1–3; and
- run examples against a freshly installed wheel outside the source tree.

### Full gates

- SDK source tests, Workflow source tests, strict SDK and root MyPy;
- Ruff format/check and `git diff --check`;
- exact implementation inventory and base verification;
- two reproducible SDK builds and unchanged Workflow artifact parity;
- no-index/no-deps fresh installation and `pip check`;
- installed SDK and Workflow tests;
- isolated `python -I` candidate imports;
- root/package/leaf privacy checks;
- AST exact-edge equality to the declared dependency table, including type-only
  edges, plus rejection of local imports and `TYPE_CHECKING` edge hiding;
- wheel members, unique names, timestamps, metadata, license, and every RECORD
  hash/size row; and
- exact bounded-request/design-document hashes.

## Exact implementation slices and inventories

Every slice below requires a separate bounded request, two-owner review, and
operator authorization. The inventories are proposals, not authorization.

### Structural slice DX-1

Purpose: replace the monolith with the chosen package without adding result
helpers or promoting a symbol.

Delete exactly:

```text
sdk/src/python/projectkoios/workflow_sdk/_child_run_serialization.py
sdk/src/python/projectkoios/workflow_sdk/_child_run_validation.py
sdk/src/python/projectkoios/workflow_sdk/child_run.py
```

Add exactly:

```text
sdk/src/python/projectkoios/workflow_sdk/child_run/__init__.py
sdk/src/python/projectkoios/workflow_sdk/child_run/structure.py
sdk/src/python/projectkoios/workflow_sdk/child_run/creation.py
sdk/src/python/projectkoios/workflow_sdk/child_run/observation.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_json.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_identity_profiles.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_port_sealing.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_validation.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_codec/__init__.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_codec/_types.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_codec/_records.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_codec/_encoding.py
sdk/src/python/projectkoios/workflow_sdk/child_run/_codec/_decoding.py
```

Modify exactly:

```text
sdk/tests/test_task_contract_slice_4_child_run.py
tests/projectkoios/workflow/architecture/test__WorkflowSdkChildRunBoundary.py
```

DX-1 retains direct constructors and ports only. `creation` owns the single
private `_CREATE_RESULT_TYPES` tuple and `observation` owns the single private
`_OBSERVE_RESULT_TYPES` tuple used by their port templates. `_codec._records`
owns private `_ChildRunCreateRecord` and `_ChildRunObserveRecord` unions for
codec dispatch and imports/reuses those exact tuple objects without duplication.
The two result constructors, two closed owner-usable aliases, and two checked
narrowing functions do not yet exist. The architecture test enforces exact AST
import-edge equality and rejects
local/type-checking-hidden edges. Every new module has exact empty `__all__`.
Fixture JSON, identities, package root, package metadata, Workflow
production code, and owner repositories remain byte-unchanged.

### Ergonomic result slice DX-2

Purpose: add the two deterministic bound result constructors, two owner-usable
closed aliases, two exact checked narrowing bridges, and no-global nominal
owner-side closure composition evidence after structural parity is accepted.

Modify exactly:

```text
sdk/src/python/projectkoios/workflow_sdk/child_run/creation.py
sdk/src/python/projectkoios/workflow_sdk/child_run/observation.py
```

Add exactly:

```text
sdk/tests/child_run_owner_fixture.py
sdk/tests/test_child_run_candidate_experience.py
```

No existing test is weakened or removed. The fixture is test-only normal Python
and is the sole definition site for the exact nominal owner ABC/evidence records,
`FakeSimulationProviderClient`, and both dependency-bearing fake actions; it is
not packaged. The new experience test imports those exact objects and contains
the helper signature, source-category, validation-timing, equivalence, split
error-method, checked narrowing/strict exhaustiveness, single-owner tuple
identity, misuse, and executable dependency-composition matrices. It defines no
duplicate nominal fixture class and does not modify an owner repository. All
`__all__` values remain empty.

### Documentation/example slice DX-3

Purpose: document the accepted candidate journeys without promotion.

Modify exactly:

```text
sdk/README.md
```

Add exactly:

```text
sdk/docs/child_run_candidate.md
sdk/tests/test_child_run_candidate_examples.py
```

The example test executes and typechecks the exact examples from the document
and imports the existing DX-2 `sdk/tests/child_run_owner_fixture.py` normally;
DX-3 neither changes nor duplicates that fixture. Every example is labeled
**unreleased candidate direct imports** and no owner repository changes.

### Optional promotion gate DX-4

DX-4 is not yet an implementation slice. Its input is adoption/usability
evidence from accepted DX-1 through DX-3. A later bounded request must decide:

- whether to promote at all;
- whether the four package-root entries are accepted;
- exact leaf `__all__` values;
- version and stability signaling;
- owner adoption/migration policy;
- package documentation and release notes; and
- release/deployment gates.

The frozen SDK package root remains unchanged under this proposal. DX-4 may
reject promotion without reverting DX-1 through DX-3.

## Effect and reversibility

DX-1 is a source-layout change with exact semantic equivalence. Before any
consumer or release exists, it is reversible by returning to checkpoint
`0b6685ef6e6a3138c8cfcb08e60b7397b4b19bb8`; no migration shim or deprecation
window is needed.

DX-2 adds two deterministic result objects, two static union aliases, two
checked narrowing functions, and owner-side composition evidence, but no SDK
effect or authority. It is reversible by removing those additions and their
tests before promotion. DX-3
is documentation/test-only and independently reversible. DX-4 is the first
slice that could create an API stability expectation and therefore cannot be
inferred from earlier acceptance.

No slice changes owner data, persistent state, runtime behavior, registry state,
payload artifacts, deployment, or remote history.

## Design stop conditions

Stop and return a revised source contract or design if any implementation needs:

- a frozen `0.1.0a1` change;
- a Slice 1–4 identity, field, canonical byte, bound, discriminant, correlation,
  or nominal-type change;
- a weaker ABC namespace/signature/finality/sealing rule;
- a result helper that derives actual runtime identity, relation evidence,
  conflict evidence, source/snapshot, retained observation, authority,
  provenance, or diagnostic codes;
- a partial command/query/result object or mutable builder;
- a compatibility file or alias for the unreleased monolith;
- a nonempty package or leaf `__all__` before DX-4;
- an SDK-root candidate export;
- dynamic imports, reflection, registries, SDK-admitted or model-originated
  arbitrary callables, paths, resources, payload bodies, or broad object
  dispatch;
- a dependency cycle hidden by local or `TYPE_CHECKING` imports;
- an owner result consumer that cannot reach `Never` from an actual ABC-typed
  port result through the checked candidate bridge under strict MyPy;
- dependency-bearing owner composition that needs a mutable global, service
  locator, registry, command-carried service, SDK callable field, or changed
  accepted port signature;
- Workflow production consumption or owner repository modification;
- runtime execution, persistence, migration, release, or deployment; or
- any file outside the exact separately authorized slice inventory.

The current sealed ABC shape deliberately permits only the required property and
hook on a concrete owner class. If an owner usability exercise demonstrates
that dependency-bearing implementations cannot be composed safely under that
shape, do not hide the problem in a helper or global registry. Stop and return
to the source-contract gate for an explicit runtime-interface decision.

## Review request

Simulations and Ingestion are asked to review this one documentation artifact
only. In particular:

- Simulations should assess whether the chosen modules, composed result objects,
  exact signatures, field-source tables, examples, and slice inventories support
  a plausible provider without obscuring evidence or authority.
- Ingestion should assess optionality, absence of adoption pressure, clean
  runtime/owner separation, and whether the narrow package root avoids an API
  dumping ground.
- Both should challenge dependency direction, validation timing, pre-promotion
  privacy, semantic-equivalence evidence, and stop conditions.

For each finding, report `FindingDisposition`, problem, concrete evidence,
consequence, and next action. Then report one `ReviewOutcome` and one
`OperatorRequest`.

Acceptance authorizes no correction, checkpoint, implementation, promotion, or
other protected action. Any next step requires separate exact operator
authorization.
