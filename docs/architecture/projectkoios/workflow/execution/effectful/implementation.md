# `projectkoios.workflow.execution.effectful` implementation

## Responsibility

The package contains exactly six modules: `__init__.py`, `keys.py`,
`history.py`, `plan.py`, `ports.py`, and `scheduler.py`. It deliberately
contains no identity factory service, persistence adapter, run engine, or owner
implementation. The shared private CPN scheduling kernel lives once at
`projectkoios.workflow.execution._scheduling`.

All durable records inherit Mothership `BaseTypedRecord`, call the parent
validation once, expose public `from_mapping`, and rely on final core
`to_json`/`from_json`. Identity preimages use
`TypedJsonMappingSerializer`. New records use frozen, slotted, keyword-only
dataclasses.

`BindingState` is imported from the canonical CPN package rather than copied
into Workflow. `WorkflowCompiler` remains the sole plan/binding producer.
`WorkflowEffectfulPlan` rejects pure and child bindings and retains an exact
compiler-object binding index. `InputMaterializer` requires object identity
membership in the admitted plan to reject reconstructed substitutions. The
`ports` module exposes the nominal `RunHistoryRepository`, `InputMaterializer`,
`OwnerRecordLoader`, and `TaskMethodHost` boundaries.

`RunHistory` validates predecessor linkage, event ordering, marking revisions,
occurrence/attempt derivation, success correlation, transition counts, and
settlement. The fold carries only validation state and performs no scheduling
or owner I/O.

`HistoryEvent` and `RunHistory` use the inherited final Mothership
`to_json()`/`from_json()` boundary directly. Concrete repository or transport
adapters own any pre-parse byte limits required by their resource boundary;
Workflow does not duplicate the core codec or impose a universal wire policy.

`WorkflowEffectfulScheduler` delegates canonical enablement and selection to
`WorkflowSequentialSchedulingKernel`, then classifies settled, routing,
effectful Task, and structured failure decisions. The pure scheduler and the
retained pure CPN replay path delegate to the same kernel; only that kernel
imports the CPN enabler and selector.

## Evidence mapping

- `test__runtime_key_contract.py`: literal independent identity preimages.
- `test__RunHistory.py`: serialization, ordering, correlation, exact-limit,
  occurrence reuse, and failure-family behavior.
- `test__effectful_ports.py`: nominal ports, substitution rejection, repository
  correlation, and pre-entry host fences.
- `test__WorkflowEffectfulPlan.py`: exact admission and route partitioning.
- `test__WorkflowEffectfulScheduler.py`: deterministic Task, routing, and empty
  selection classification without mutation.
- `test__EffectfulExecutionEea2.py`: package, kernel ownership, and policy
  architecture checks.

This implementation is prerelease EEA-2 evidence and authorizes no effect.
