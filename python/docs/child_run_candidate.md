# Child-run candidate guide

## Status and non-adoption boundary

This guide is executable conformance evidence for
**unreleased candidate direct imports** from
`projectkoios-workflow-sdk==0.2.0a1`. The candidate reports
`WORKFLOW_SDK_VERSION == "0.2.0a1"`.

The examples do not add names to any `__all__`, promote a public API, promise
compatibility, recommend production use, or request owner adoption. Direct
importability is not support or stability. The examples issue no authority and
perform no child-run, registry, persistence, network, credential, or deployment
action by themselves.

## Direct-import surface

Owner examples import candidate names explicitly from exactly one relevant leaf:

- `projectkoios.workflow.sdk.workflow.child.creation`; or
- `projectkoios.workflow.sdk.workflow.child.observation`.

`projectkoios.workflow.sdk.workflow.child.structure` contains shared nominal evidence,
but owner implementation examples do not import it. The SDK root retains only
`WORKFLOW_SDK_CONTRACT_ID` and `WORKFLOW_SDK_VERSION` in its frozen `__all__`.
The `task`, `workflow`, and `workflow.child` package initializers are documentation-only.
The `creation`, `observation`, and `structure` leaves retain empty `__all__`
tuples. No candidate name is available from either package root.

## Source Workflow correlation

A `ChildRunCreateCommand` is constructed with the exact immutable child
`Workflow` authoring value and retains only its derived `TaskContentIdentity`.
Payload admissions are checked against argument ports on the Workflow's
`TaskConstructorBoundary` and `TaskMethodBoundary` records; export declarations
are checked against payload-valued result and error ports on its method
boundaries.
`ChildRunRuntimeRelation` and `ChildRunObserveQuery` correlate that same Workflow
content identity with the exact separately compiled execution-plan identity.

The obsolete `WorkflowDefinition`, port-declaration, definition-revision, and
private identity-preimage models are absent. The private codec uses the standard
`projectkoios.serialization` canonical typed-JSON mapping boundary and requires
the exact source `Workflow` plus creator deployment binding only when decoding a
creation command. No source Workflow is retained as runtime state.

## Compose a creator

The following is an **unreleased candidate direct imports** example. The owner
factory closes over one externally supplied exact deployment binding and one
nominal action. The SDK receives neither the action nor an arbitrary callable.

```python
# dx3-example: creator-composition
from owner_child_actions import SimulationChildAction
from projectkoios.workflow.sdk.workflow.child.creation import (
    ChildRunCreateCommand,
    ChildRunCreateResult,
    ChildRunCreateResults,
    ChildRunCreator,
    ChildRunCreatorDeploymentBinding,
)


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

The port validates the command before invoking the hook and validates the exact
terminal result afterward. The owner action supplies the actual run,
net-instance, and retained-observation evidence. The result helper correlates
that evidence with the already validated command; it does not create or discover
a runtime child.

## Compose an observer

The following is an **unreleased candidate direct imports** example. The owner
action supplies a complete relation, snapshot, and retained-observation record.

```python
# dx3-example: observer-composition
from owner_child_actions import SimulationObservationAction
from projectkoios.workflow.sdk.workflow.child.observation import (
    ChildRunObserveQuery,
    ChildRunObserveResult,
    ChildRunObserveResults,
    ChildRunRegistryObserver,
)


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

The helper verifies query correlation. It does not locate a registry,
reconstruct a relation, replace a requested snapshot, or infer observation
evidence.

## Handle create results exhaustively

The following is an **unreleased candidate direct imports** example. It narrows
an actual ABC return through the checked bridge and preserves the exact nominal
result object. It introduces no string status or parallel owner-defined union.

```python
# dx3-example: exhaustive-create
from typing import assert_never

from projectkoios.workflow.sdk.workflow.child.creation import (
    ChildRunCreateCommand,
    ChildRunCreateConflict,
    ChildRunCreated,
    ChildRunCreateError,
    ChildRunCreateExactExisting,
    ChildRunCreateIndeterminate,
    ChildRunCreateRejected,
    ChildRunCreateResult,
    ChildRunCreator,
    narrow_child_run_create_result,
)


def consume_create(
    *, creator: ChildRunCreator, command: ChildRunCreateCommand
) -> ChildRunCreateResult:
    outcome = narrow_child_run_create_result(
        result=creator.create(command=command)
    )
    match outcome:
        case ChildRunCreated():
            return outcome
        case ChildRunCreateExactExisting():
            return outcome
        case ChildRunCreateConflict():
            return outcome
        case ChildRunCreateRejected():
            return outcome
        case ChildRunCreateIndeterminate():
            return outcome
        case ChildRunCreateError():
            return outcome
        case unreachable:
            assert_never(unreachable)
```

Strict MyPy proves the final capture is `Never`. Callers can perform
variant-specific work inside the same nominal patterns without an unchecked
cast, private import, string discriminator, ignored type error, or changed port
signature.

## Handle observe results exhaustively

The following is an **unreleased candidate direct imports** example. It keeps
the observer result nominal from the port through exhaustive handling.

```python
# dx3-example: exhaustive-observe
from typing import assert_never

from projectkoios.workflow.sdk.workflow.child.observation import (
    ChildRunObservedAbsent,
    ChildRunObservedConflict,
    ChildRunObservedExactExisting,
    ChildRunObserveError,
    ChildRunObserveIndeterminate,
    ChildRunObserveQuery,
    ChildRunObserveResult,
    ChildRunRegistryObserver,
    narrow_child_run_observe_result,
)


def consume_observation(
    *, observer: ChildRunRegistryObserver, query: ChildRunObserveQuery
) -> ChildRunObserveResult:
    outcome = narrow_child_run_observe_result(
        result=observer.observe(query=query)
    )
    match outcome:
        case ChildRunObservedExactExisting():
            return outcome
        case ChildRunObservedAbsent():
            return outcome
        case ChildRunObservedConflict():
            return outcome
        case ChildRunObserveIndeterminate():
            return outcome
        case ChildRunObserveError():
            return outcome
        case unreachable:
            assert_never(unreachable)
```

The checked bridge rejects unsupported direct inputs before narrowing. The
consumer neither duplicates the closed outcome family nor converts nominal
results into string tags.

## Platform and owner responsibility split

The platform constructs complete `ChildRunCreateCommand` and
`ChildRunObserveQuery` records from already issued or computed nominal values.
It supplies the immutable creator binding and calls the relevant port. The
platform remains responsible for orchestration, scheduling, occurrence history,
retry versus recurrence, persistence, and authoritative CPN state.

The owner performs its provider or registry operation behind its nominal action
boundary and returns complete evidence. It owns client concurrency, credentials,
transport, shutdown, and error-code meaning. The SDK validates and correlates
records but does not mint authority, provenance, deployment, request, target,
run, snapshot, relation, conflict, observation, or payload evidence.

The test-only example builder constructs fresh deterministic nominal fixtures so
tests can execute without an external effect. It is not imported by production
code or shown as an owner dependency.

## Validation and failure timing

Commands and queries are exact-validated before an owner hook runs. Invalid
inputs therefore cannot invoke the owner action. Exact terminal result families
are validated after the hook returns. Owner exceptions propagate unchanged.

`ChildRunCreateResults` and `ChildRunObserveResults` bind construction to one
validated command or query and reject correlation mismatches at construction
time. No-evidence error methods preserve exact absence; observation-bearing
methods require complete nominal evidence. The helpers do not call owner hooks.

Concrete port implementations remain nominal ABC subclasses validated and
sealed at runtime. That sealing enforces the SDK contract; it is not a hostile
code security sandbox.

## What this candidate does not provide

This candidate does not provide a scheduler, worker daemon, provider adapter,
registry database, effect lifecycle, persistence layer, credential manager,
payload resolver, deployment lookup, retry policy, migration shim, plugin
registry, or service locator.

It accepts no model-originated Python, callable, import, expression, path,
registry, resource, payload body, credential, deployment choice, or authority.
The examples do not execute arbitrary code or convert declarative model output
into runtime capability.

## Promotion remains separate

DX-3 documents direct candidate leaves and executable evidence only. It does not
change root discovery, stability signaling, owner policy, release notes, or
version metadata. Any decision to promote names, populate leaf or package
`__all__`, adopt in an owner, publish, release, or deploy belongs to a later
separately reviewed and authorized DX-4 gate. DX-4 may reject promotion without
reverting this documentation evidence.
