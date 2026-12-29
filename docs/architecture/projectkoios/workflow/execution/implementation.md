# `projectkoios.workflow.execution` implementation

## Responsibility

The source package contains route-specific `pure` and `effectful` subpackages
plus one private `_scheduling.py` kernel. Pure classes remain pure-only. EEA-3
preserves their public behavior while using the EEA-2 canonical CPN enablement,
selection, common outcome classification, and compiler-route classification
kernel for effectful replay and live coordination. The development coordinator
continues to consume the same kernel.

```text
src/python/projectkoios/workflow/execution/
  _scheduling.py  # sole canonical observation and route-classification authority
  pure/           # pure plan, decision mapping, executor, records, replay
  effectful/      # keys, history, plan, scheduler, replay, bounded engine, ports
```

`WorkflowCompiler` in `projectkoios.workflow.compilation` is the only plan and
implementation-binding producer. Execution code consumes those immutable
values. Canonical CPN values remain in `projectkoios.petrinet.cpn`; execution
must not duplicate marking state or infer scheduling from retained history.

## Current maturity

The effectful engine combines EEA-1 identities and history, EEA-2 plan
admission and scheduling, and EEA-3 pure retained replay and one-transition
coordination. Admission validates installed-profile compatibility and exact
compiler route coverage. It rejects pure and child bindings.

EEA-4 adds `TaskMethodPreparationResult` and `StartAuthorizationAdmitter` in
`effectful/ports.py`. `effectful/engine.py` enforces the public-start checks
and provides `WorkflowEffectfulOutcomeAdmission` for supplied retained records.
No concrete history backend, owner adapter, reconciliation, cancellation,
worker scheduling, or deployment composition is included.

## Evidence mapping

- `tests/projectkoios/workflow/execution/pure/` verifies the pure boundary.
- `tests/projectkoios/workflow/execution/effectful/` verifies EEA-1 records and
  ports, EEA-2 plan/scheduling, EEA-3 replay/engine behavior, and EEA-4
  preparation, authorization, restart fencing, and retained-outcome admission.
- `tests/projectkoios/workflow/architecture/test__EffectfulExecutionEea3.py`
  verifies engine/replay documentation, exports, and policy boundaries.
- `tests/projectkoios/workflow/architecture/test__EffectfulExecutionEea4.py`
  checks admission exports and structural boundaries.
- `python/tests/projectkoios/petrinet/cpn/binding/test__BindingState.py`
  verifies canonical CPN binding-state representation.

These checks do not exercise a concrete operation owner.
