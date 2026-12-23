# `projectkoios.workflow.execution.effectful` implementation

## Responsibility

The package contains EEA-1 key/history/port foundations, the EEA-2 plan and
scheduler, and the EEA-3 `engine.py` and `replay.py` modules. It deliberately
contains no identity factory service, persistence adapter, owner implementation,
queue, or lease. The shared private CPN scheduling kernel lives once at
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
settlement. The fold carries only structural validation state. The success
record now derives a versioned admission identity that independently binds the
compiler binding, occurrence, attempt, and exact owner outcome content.

`HistoryEvent` and `RunHistory` use the inherited final Mothership
`to_json()`/`from_json()` boundary directly. Concrete repository or transport
adapters own any pre-parse byte limits required by their resource boundary;
Workflow does not duplicate the core codec or impose a universal wire policy.

`WorkflowEffectfulScheduler` delegates canonical enablement and selection to
`WorkflowSequentialSchedulingKernel`, then classifies settled, routing,
effectful Task, and structured failure decisions. `WorkflowEffectfulReplay`
repeats those observations and canonical CPN firings over retained evidence.
`WorkflowEffectfulEngine` loads and replays first, commits at most one live
transition, and permits host `start` only after this call receives the direct
new-append acknowledgement for intent linkage. Idempotence or exact readback
returns waiting without owner entry. The pure scheduler and retained pure CPN
replay path continue to
delegate to the shared kernel; only that kernel imports the CPN enabler and
selector.

## Evidence mapping

- `test__runtime_key_contract.py`: literal independent identity preimages.
- `test__RunHistory.py`: serialization, ordering, correlation, exact-limit,
  occurrence reuse, and failure-family behavior.
- `test__effectful_ports.py`: nominal ports, substitution rejection, repository
  correlation, and pre-entry host fences.
- `test__WorkflowEffectfulPlan.py`: exact admission and route partitioning.
- `test__WorkflowEffectfulScheduler.py`: deterministic Task, routing, and empty
  selection classification without mutation.
- `test__effectful_execution_eea3.py`: artifact-owned verification of all five
  exact owner outcomes, literal success admission, restart fences, crash
  partitions, replay, routing, settlement, transition limits, and repository
  readback.
- `test__EffectfulExecutionEea3.py`: engine/replay architecture, public exports,
  and rationale-comment policy checks.

This implementation is prerelease EEA-3 evidence. Its tests use a non-effecting
host and authorize no owner effect, EEA-4 integration, release, or deployment.
