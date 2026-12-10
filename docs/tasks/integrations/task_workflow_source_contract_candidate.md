# Task and Workflow source contract candidate

> **Status:** unreleased architecture candidate. This document does not authorize adoption, publication, release, or deployment.

## Ownership

Mothership owns canonical immutable Task semantics through
`projectkoios.tasks.base.Task`. Workflow SDK extends that nominal type; it does
not copy or wrap the Mothership fields into a parallel Task root.

The hierarchy is:

```text
projectkoios.tasks.base.Task
    └── projectkoios.workflow.sdk.task.Task
          └── projectkoios.workflow.sdk.workflow.Workflow
```

There is no leaf marker subclass and no compatibility alias for one. An ordinary
SDK `Task` is directly constructible. `Workflow` is the only SDK specialization
and marks a separately compiled and persisted execution boundary.

## SDK Task

An SDK Task retains the inherited Mothership Task state and adds only immutable
Workflow authoring state:

- one bounded portable CPN fragment;
- constructor-entry boundaries;
- declared method-exit boundaries;
- exact payload, result, unit-result, and closed error contracts;
- a parent-local immutable mapping from child names to SDK `Task` values;
- route and contract-version state; and
- a content-derived identity.

Conceptually:

```python
@dataclass(frozen=True, slots=True)
class Task(MothershipTask, BaseTypedRecord):
    tasks: Mapping[str, Task]
    fragment: CpnFragment
    constructor_boundary: TaskConstructorBoundary
    method_boundaries: tuple[TaskMethodBoundary, ...]
```

The accepted constructor may take a mapping, but it must copy, validate, order,
and freeze that mapping. Retaining a caller-owned mutable `dict` is forbidden.
Keys are bounded parent-local semantic names. Values must satisfy nominal SDK
`Task` membership. The graph must reject self-reference and cycles.

An empty child mapping identifies a leaf structurally. A nonempty mapping makes
the Task composite without changing its nominal class. The same immutable Task
may occur under distinct parent-local names.

Constructors and declared methods are authoring boundaries only. Constructors
bind typed entry values. Declared methods return immutable typed exit references.
Workflow runtime never invokes a source method body, persists a bound method, or
treats an arbitrary callable as execution authority.

## Workflow

`Workflow(Task)` inherits the Task mini-net and child mapping. Its distinct
meaning is execution ownership: the compiler creates a separate canonical plan,
and runtime creates separately persisted Workflow runs and occurrences.

When compiling a parent Task:

- an ordinary child Task contributes its validated namespaced fragment to the
  parent flat CPN plan;
- a child whose nominal type is `Workflow` becomes a hierarchical child-plan
  binding and retains a separate flat CPN plan.

A source `Workflow` is not a run and owns no mutable marking, scheduling state,
retry state, repository, provider, credentials, or child-run authority.

## Serialization and identity

All state-bearing SDK records use
`projectkoios.serialization.records.BaseTypedRecord`. Concrete records implement
explicit `_mapping()` and public `from_mapping()` methods. Project Koios serialization
exclusively owns typed values, canonical JSON, and conversion to and from bytes.

The SDK must not implement parallel serializers, per-record `*_bytes()` helpers,
dump/load helpers, preimage decoders, serializer registries, or canonical-JSON
validation frameworks. Content identity is derived by hashing the standard
canonical serialization of an explicit typed semantic mapping that excludes the
derived identity itself.

Task source objects are immutable authoring values. Workflow persists compiled
plans, occurrences, typed records, and payload references—not live Python Task,
CPN-engine, SNAKES, provider, or repository objects. Python pickle is not a supported contract; standard Project Koios typed serialization is the only durable boundary.

## Validation

Validation is explicit and class-owned:

- inherited Mothership invariants run through `super().__post_init__()`;
- SDK `Task` validates its fragment, boundaries, child mapping, and identity state;
- `Workflow` calls `super().__post_init__()` and validates only its additional
  execution-boundary state;
- concrete closed record fields use exact-type checks;
- extensible nominal Task boundaries use `isinstance(value, Task)` so Workflow
  values remain substitutable; and
- no reflection framework, metaclass registry, arbitrary callable discovery, or
  new validation dependency is admitted.

## Execution routes

A route is Task state, not a Python subclass. Pure Tasks use the nominal SDK
`Firer` boundary. Effectful Tasks use the separately reviewed durable effect
lifecycle. Effectful work never executes through the pure `Firer`.

Replay re-admits retained outcomes and never repeats a completed external effect.
Compilation, scheduling, persistence, effects, reconciliation, completion, and
runtime garbage collection remain Workflow-service responsibilities.

## Gates

The Mothership Git pin proves development-source compatibility only. Exact
artifact designation, external-owner adoption, publication, release, and
deployment remain separately gated. No compatibility package or alias is
created for superseded source models.
