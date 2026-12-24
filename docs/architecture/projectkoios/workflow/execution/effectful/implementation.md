# `projectkoios.workflow.execution.effectful` implementation

## Responsibility

The package contains EEA-1 key/history/port foundations, the EEA-2 plan and
scheduler, EEA-3 engine/replay, and EEA-4 Workflow-owned preparation,
authorization, and retained-outcome admission contracts. It deliberately
contains no identity factory service, persistence adapter, owner implementation,
current-grant policy, queue, provider, or lease.

All durable records inherit Mothership `BaseTypedRecord`, expose public
`from_mapping`, and use inherited final JSON boundaries. Identity preimages use
`TypedJsonMappingSerializer`. New records are frozen, slotted, keyword-only
dataclasses. Runtime-enforced interfaces are nominal ABCs with final public
template methods.

Canonical `BindingState` remains owned by the CPN package. `RunHistory` and
`RunHistoryRepository` own compact generic history and its authority boundary.
`OwnerRecordLoader` owns query-only exact retained-record lookup.
`WorkflowEffectfulPlan` retains exact compiler-owned binding objects, while
`WorkflowEffectfulScheduler` delegates all CPN observation to the single
`WorkflowSequentialSchedulingKernel`.

`InputMaterializer`, `TaskMethodHost`, `StartAuthorizationAdmitter`, and
`WorkflowEffectfulOutcomeAdmission` reject equal reconstructions at boundaries
where object identity is the plan-coverage proof. `TaskMethodPreparationResult`
carries the exact `RetainedIntent` and one closed owner disposition.
`StartAuthorizationAdmissionResult` carries one closed current-application
result and exact run, binding, occurrence, attempt, retained-intent,
owner-reference, and authorization-reference correlation.

`WorkflowEffectfulEngine` invokes owner preparation before generic intent
linkage, then permits `TaskMethodHost.start` only after three affirmative facts
from the current call: direct `APPENDED`, `NEWLY_REGISTERED_PRISTINE`, and
`ADMITTED`. Every other preparation, repository, or authorization family fails
closed with zero public starts. A retained intent on restart never becomes a
re-entry grant.

`_HistoryEventAppender` owns complete `HistoryEvent` construction and generic
append/readback handling. Exact readback proves only the proposal as current
head. `WorkflowEffectfulOutcomeAdmission.validate` is pure and delegates SDK
outcome validation without owner discovery. `admit` appends the complete
outcome-link event while preserving direct `APPENDED`, `IDEMPOTENT`, `CONFLICT`,
and `INDETERMINATE` statuses. All five owner outcomes remain exact and owner
classification remains outside Workflow.

## Evidence mapping

- `test__effectful_ports.py`: nominal ABCs, non-overridable templates,
  preparation serialization, exact binding coverage, and authorization result
  substitution rejection.
- `test__effectful_execution_eea3.py`: all five owner outcomes, preparation and
  authorization zero-start partitions, restart fencing, external outcome
  admission, exact-head readback, replay, routing, settlement, and repository
  uncertainty.
- `test__EffectfulExecutionEea4.py`: architecture topology, public exports,
  pre-start ordering, public admission purity, and changed-scope policy checks.

The tests use owner-free local fakes. Passing establishes bounded software
evidence only; it does not prove a concrete grant adapter, owner journal,
References integration, effect safety, or production readiness.
